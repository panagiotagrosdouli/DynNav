"""Known-pose RGB-D training on the rendered C23/C24 ROS 2 bag."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import torch
from mcap_ros2.reader import read_ros2_messages

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'authentic_late'))
from rgbd_mapping import nerf

F = 80/np.tan(1.047/2)
OUT = Path('robots/rgbd')
torch.set_num_threads(2)


def frames(root,rid):
    trajectory = np.loadtxt(root/f'{rid}_ground_truth.csv',delimiter=',',skiprows=1)
    bag = root/'bag/bag_0.mcap'
    expected = json.loads(next(Path('contributions').glob(rid[1:]+'_*/robot/rendered.json')).read_text())
    if hashlib.sha256(bag.read_bytes()).hexdigest()!=expected['mcap_sha256']:
        raise ValueError('bag provenance')
    streams = {}
    topics = ['/model/'+rid.lower()+'/'+s for s in ('rgb','depth')]
    for r in read_ros2_messages(str(bag),topics=topics):
        m = r.ros_msg
        t = m.header.stamp.sec + m.header.stamp.nanosec*1e-9
        if not trajectory[0,0]<=t<=trajectory[-1,0]:
            continue
        if m.encoding not in ('rgb8','32FC1') or (m.width,m.height)!=(160,120):
            raise ValueError('unexpected image format')
        streams.setdefault(t,{})[r.channel.topic.split('/')[-1]]=bytes(m.data)
    rows = []
    for t,pair in sorted(streams.items()):
        if len(pair)!=2:
            continue
        depth = np.frombuffer(pair['depth'],'<f4').reshape(120,160)
        color = np.frombuffer(pair['rgb'],'u1').reshape(120,160,3)
        v,u = np.mgrid[0:120:4,0:160:4].reshape(2,-1)
        z = depth[v,u]
        valid = (z>.1)&(z<5)
        v,u,z = v[valid],u[valid],z[valid]
        # RGB origin is 11 cm to the left of the depth optical center.
        col = np.rint(u+.11*F/z).astype(int)
        ok = col<160
        v,col,z = v[ok],col[ok],z[ok]
        x,y,a = (np.interp(t,trajectory[:,0],trajectory[:,i]) for i in (1,2,3))
        c,s = np.cos(a),np.sin(a)
        R = np.array([[c,-s,0],[s,c,0],[0,0,1]])
        origin = np.array([x,y,0])+R@np.array([.215,.055,.225])
        rays = np.stack([np.ones(len(z)),(79.5-col)/F,(59.5-v)/F],1)@R.T
        rows.append(dict(t=t,origin=origin,directions=rays,depth=z,rgb=color[v,col]/255.,
                         points=origin+rays*z[:,None],R=R,uv=np.stack([col,v],1)))
    if len(rows)<8:
        raise ValueError(f'only {len(rows)} paired frames')
    return rows


def splat(train,test):
    torch.manual_seed(23)
    def tensor(x):
        return torch.as_tensor(x, dtype=torch.float32)
    pts = np.concatenate([r['points'] for r in train])
    rgb = np.concatenate([r['rgb'] for r in train])
    ix = np.random.default_rng(23).choice(len(pts),256,replace=False)
    mu = tensor(pts[ix]).requires_grad_()
    color = torch.logit(tensor(rgb[ix]).clamp(.01,.99)).requires_grad_()
    scale = torch.full((len(ix),),-3.,requires_grad=True)
    opacity = torch.zeros(len(ix),requires_grad=True)
    optimizer = torch.optim.Adam([mu,color,scale,opacity],lr=.008)

    def loss(r):
        p = (mu-tensor(r['origin']))@tensor(r['R'])
        order = p[:,0].argsort()
        x,y,z = p[order].T
        d = x.clamp(min=.1)
        uv = torch.stack([79.5-F*y/d,59.5-F*z/d],1)
        delta = tensor(r['uv'])[:,None]-uv
        # First-order projection of isotropic world covariance via pinhole Jacobian.
        slope = torch.stack([y/d,z/d],1)
        mahal = delta.square().sum(-1)-(delta*slope).sum(-1).square()/(1+slope.square().sum(-1))
        var = (scale.exp()[order]*F/d).square()+.25
        alpha = opacity.sigmoid()[order]*torch.exp(-.5*mahal.clamp(min=0)/var)*(x>.1)
        trans = torch.cumprod(1-alpha+1e-8,dim=1)
        weights = alpha*torch.cat([torch.ones_like(trans[:,:1]),trans[:,:-1]],1)
        pred = weights@color.sigmoid()[order]
        depth = weights@d+5*trans[:,-1]
        return (pred-tensor(r['rgb'])).square().mean(),(depth-tensor(r['depth'])).square().mean()

    history = []
    for i in range(240):
        mse,geom = loss(train[i%len(train)])
        total = mse+.05*geom
        optimizer.zero_grad()
        total.backward()
        optimizer.step()
        history.append(total.item())
    with torch.no_grad():
        metrics = np.array([[v.item() for v in loss(r)] for r in test]).mean(0)
        np.savez_compressed(OUT/'c23.npz',mu=mu.numpy(),rgb=color.sigmoid().numpy(),
                            sigma=scale.exp().numpy(),alpha=opacity.sigmoid().numpy())
        with (OUT/'c23.ply').open('w') as f:
            f.write('ply\nformat ascii 1.0\nelement vertex 256\nproperty float x\nproperty float y\nproperty float z\nproperty uchar red\nproperty uchar green\nproperty uchar blue\nend_header\n')
            np.savetxt(f,np.c_[mu.numpy(),color.sigmoid().numpy()*255],fmt='%.6f %.6f %.6f %d %d %d')
    return dict(seed=23,loss=history,rgb_mse=metrics[0],depth_rmse_m=np.sqrt(metrics[1]),
                constant_mse=np.mean([np.mean((r['rgb']-rgb.mean(0))**2) for r in test]))


if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    for rid in ('C23','C24'):
        data = frames(Path(sys.argv[1]),rid)
        cut = len(data)*3//4
        result = (splat if rid=='C23' else lambda a,b:nerf(a,b,OUT))(data[:cut],data[cut:])
        result.update(train_frames=cut,trajectory=[[r['t'],*r['origin'],np.arctan2(r['R'][1,0],r['R'][0,0])] for r in data])
        (OUT/f'{rid}.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
