"""Small learned models for rendered sensor missions. No synthetic measurements."""
import json
import sys
from pathlib import Path

import numpy as np

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'contributions/12_diffusion_occupancy'))
sys.path.insert(0,str(ROOT/'contributions/15_neuromorphic_sensing'))
from diffusion_occupancy import DiffusionOccupancyConfig, DiffusionOccupancyPredictor
from neuromorphic_sensing import DVSSimulator, DVSSimulatorConfig, event_to_time_surface

PARAMS=Path(__file__).with_name('perception.json')


def occupancy(scan):
    a=scan.angle_min+np.arange(len(scan.ranges))*scan.angle_increment
    r=np.asarray(scan.ranges)
    ok=np.isfinite(r)&(r>scan.range_min)&(r<min(scan.range_max,3.8))
    x,y=np.floor(8+2*np.stack([r[ok]*np.cos(a[ok]),r[ok]*np.sin(a[ok])])).astype(int)
    image=np.zeros((16,16))
    image[x,y]=1
    return image


def design(x,cond):
    return np.stack([x,cond,np.roll(cond,1,0),np.roll(cond,-1,0),
                     np.roll(cond,1,1),np.roll(cond,-1,1),np.ones_like(x)],-1)


class Score:
    def __init__(self,weights):
        self.weights=np.asarray(weights)

    def forward(self,x,t,cond):
        return design(x,cond)@self.weights[t]


def predictor():
    return DiffusionOccupancyPredictor(DiffusionOccupancyConfig(grid_h=16,grid_w=16,T=12,n_samples=8))


class Events:
    def __init__(self):
        self.sim=DVSSimulator(DVSSimulatorConfig(height=120,width=160,noise_rate=0.))
        self.last=None

    def features(self,msg):
        if msg.encoding!='rgb8' or (msg.height,msg.width)!=(120,160):
            raise ValueError('RGB frame format')
        gray=np.frombuffer(bytes(msg.data),dtype=np.uint8).reshape(120,160,3).mean(2)/255.
        t=msg.header.stamp.sec*1000000+msg.header.stamp.nanosec/1000
        dt=t-self.last if self.last is not None else 1.
        self.last=t
        if dt<=0:
            raise ValueError('non-monotone frame')
        events=self.sim.process_frame(gray,dt)
        # Discard random sub-frame jitter. The camera provides only frame times.
        surface=event_to_time_surface([e._replace(timestamp_us=t) for e in events],120,160)
        return surface.reshape(4,30,4,40,2).mean((1,3)).reshape(16,2)


def frames(root,rid,topics):
    import hashlib

    from mcap_ros2.reader import read_ros2_messages
    rec=json.loads(next((ROOT/'contributions').glob(rid[1:]+'_*/robot/rendered.json')).read_text())
    bag=root/str(rec['artifact'])/'bag/bag_0.mcap'
    if hashlib.sha256(bag.read_bytes()).hexdigest()!=rec['mcap_sha256']:
        raise ValueError('archive mismatch')
    pairs={}
    for m in read_ros2_messages(str(bag),topics=['/model/'+rid.lower()+'/'+topic for topic in topics]):
        a=m.ros_msg.header.stamp
        pairs.setdefault((a.sec,a.nanosec),{})[m.channel.topic.split('/')[-1]]=m.ros_msg
    return [v for k,v in sorted(pairs.items()) if len(v)==len(topics)]


def events_data(root,rid):
    processor=Events()
    X,Y=[],[]
    for pair in frames(root,rid,['rgb','depth']):
        f=processor.features(pair['rgb'])
        z=np.frombuffer(bytes(pair['depth'].data),dtype='<f4').reshape(120,160)
        near=((z>.1)&(z<1.5)).reshape(4,30,4,40).mean((1,3)).reshape(-1)
        X.append(f)
        Y.append(near)
    return np.vstack(X[1:]),np.concatenate(Y[1:])


def train(root):
    pred=predictor()
    train=[]
    for rid in ['C01','C03','C04','C06']:
        images=[occupancy(p['scan']) for p in frames(root,rid,['scan'])]
        train.extend(zip(images,images[1:], strict=False))
    weights=[]
    for t in range(12):
        xs,ys=[],[]
        for prev,current in train:
            noisy,noise=pred.q_sample(current,t)
            xs.append(design(noisy,prev).reshape(-1,7))
            ys.append(noise.ravel())
        weights.append(np.linalg.lstsq(np.vstack(xs),np.concatenate(ys),rcond=None)[0].tolist())
    pred.score_net=Score(weights)
    test=[occupancy(p['scan']) for p in frames(root,'C12',['scan'])]
    error=[[(pred.predict_risk([p])['mean']-q)**2,(p-q)**2] for p,q in zip(test,test[1:], strict=False)]
    training=[events_data(root,i) for i in ['C11','C24']]
    x=np.vstack([v[0] for v in training])
    y=np.concatenate([v[1] for v in training])
    xt,yt=events_data(root,'C23')
    # No intercept, so a blank event field cannot manufacture an obstacle.
    w=np.linalg.solve(x.T@x+.001*np.eye(2),x.T@y)
    result=dict(diffusion_weights=weights,train_pairs=len(train),test_pairs=len(error),
                diffusion_and_persistence_mse=np.mean(error,axis=(0,2,3)).tolist(),
                event_weights=w.tolist(),event_train_regions=len(y),event_holdout_regions=len(yt),
                event_mse=float(np.mean((np.clip(xt@w,0,1)-yt)**2)),
                constant_mse=float(np.mean((y.mean()-yt)**2)))
    PARAMS.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')


if __name__=='__main__':
    train(Path(sys.argv[1]))
