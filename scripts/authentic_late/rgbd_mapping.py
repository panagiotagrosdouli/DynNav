"""C23 native Gaussian map and C24 small trained volumetric field on TUM RGB-D."""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation

ROOT=Path(__file__).resolve().parents[2]

def sha(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(2**20),b""):h.update(chunk)
    return h.hexdigest()

def lines(path):
    return [s.split() for s in path.read_text().splitlines() if s.strip() and not s.startswith("#")]

def match(a,times):
    times=np.asarray(times,dtype=float)
    if times.ndim!=1 or not len(times) or not np.isfinite(times).all() or not np.isfinite(a) or np.any(np.diff(times)<=0):
        raise ValueError("Invalid timestamp sequence")
    i=np.searchsorted(times,a)
    opts=[j for j in (i-1,i) if 0<=j<len(times)]
    return min(opts,key=lambda j:abs(times[j]-a))

def frames(root):
    rgb=lines(root/"rgb.txt");depth=lines(root/"depth.txt")
    poses=np.asarray(lines(root/"groundtruth.txt"),float)
    if not rgb or not depth or poses.ndim!=2 or poses.shape[1]!=8 or not np.isfinite(poses).all():
        raise ValueError("Invalid RGB-D source tables")
    rt=np.array([float(x[0]) for x in rgb])
    dt=np.array([float(x[0]) for x in depth])
    if not np.isfinite(rt).all() or np.any(np.diff(rt)<=0):
        raise ValueError("RGB timestamps must be strictly increasing")
    # TUM registered RGB-D, default calibration without undistortion.
    fx=fy=525.;cx=319.5;cy=239.5
    u,v=np.meshgrid(np.arange(16,640,16),np.arange(16,480,16))
    rays=np.stack([(u-cx)/fx,(v-cy)/fy,np.ones_like(u)],axis=-1).reshape(-1,3)
    records=[];used_depth=set()
    for idx in np.linspace(0,len(rgb)-1,45,dtype=int):
        t=float(rgb[idx][0]);di=match(t,dt);gi=match(t,poses[:,0])
        if di in used_depth or abs(dt[di]-t)>.02 or abs(poses[gi,0]-t)>.02:continue
        with Image.open(root/rgb[idx][1]) as image:
            color=np.asarray(image.convert("RGB"))
        with Image.open(root/depth[di][1]) as image:
            depth_image=np.asarray(image,dtype=float)
        if color.shape!=(480,640,3) or depth_image.shape!=(480,640):
            raise ValueError("Unexpected RGB-D shape")
        z=depth_image[v,u].ravel()/5000.
        c=color[v,u].reshape(-1,3)/255.
        good=np.isfinite(z)&(z>.15)&(z<5.)
        q=poses[gi,4:8]
        if abs(np.linalg.norm(q)-1)>1e-2:
            raise ValueError("Invalid pose quaternion")
        R=Rotation.from_quat(q).as_matrix();origin=poses[gi,1:4]
        direction=rays[good]@R.T
        points=origin+direction*z[good,None]
        if len(points)<300:continue
        used_depth.add(di)
        records.append(dict(index=int(idx),rgb_path=rgb[idx][1],depth_path=depth[di][1],rgb_time=t,depth_time=float(dt[di]),pose_time=float(poses[gi,0]),origin=origin,directions=direction,depth=z[good],rgb=c[good],points=points))
    if len(records)<20:raise ValueError(f"Too few associated RGB-D frames: {len(records)}")
    return records,dict(fx=fx,fy=fy,cx=cx,cy=cy,depth_factor=5000,association_tolerance_s=.02,calibration="TUM default registered RGB-D pinhole, no undistortion")

def gaussian(train,test,out):
    path=ROOT/"contributions/23_gaussian_splatting_mapper/gaussian_splatting_map.py"
    spec=importlib.util.spec_from_file_location("native_gs",path)
    m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
    g=m.GaussianSplattingMap(m.GSMapConfig(max_gaussians=1800))
    train_points=[]
    for f in train:
        ix=np.linspace(0,len(f["points"])-1,60,dtype=int)
        g.add_frame(f["points"][ix],f["rgb"][ix])
        train_points.append(f["points"][ix])
    centers=np.asarray([x.mu for x in g.gaussians])
    if len(centers)<20:raise ValueError("No map")
    base=np.concatenate(train_points)
    held=np.concatenate([f["points"] for f in test])
    def metric(points):
        dist,_=cKDTree(points).query(held)
        return dict(points=len(points),heldout_nearest_rmse_m=float(np.sqrt(np.mean(dist**2))),heldout_median_m=float(np.median(dist)),fraction_within_5cm=float(np.mean(dist<=.05)))
    np.savez_compressed(out/"c23_native_gaussian_map.npz",mu=centers,cov=np.asarray([x.cov for x in g.gaussians]),alpha=np.asarray([x.alpha for x in g.gaussians]),color=np.asarray([x.color for x in g.gaussians]))
    return dict(scope="original incremental Gaussian geometry mapper; not differentiable 3DGS renderer or learned Gaussian model",train_points=len(base),test_points=len(held),native_gaussians=metric(centers),raw_training_point_cloud=metric(base))

def nerf(train,test,out):
    import torch
    from torch import nn

    class Field(nn.Module):
        def __init__(self):
            super().__init__()
            self.net=nn.Sequential(nn.Linear(27,48),nn.ReLU(),nn.Linear(48,48),nn.ReLU(),nn.Dropout(.10),nn.Linear(48,4))
        def forward(self,p):
            features=[p]
            for k in range(4):
                features.extend((torch.sin((2**k)*math.pi*p),torch.cos((2**k)*math.pi*p)))
            y=self.net(torch.cat(features,-1))
            return torch.sigmoid(y[...,:3]),torch.nn.functional.softplus(y[...,3])

    # Rays are parameterized by optical z (directions need not be unit vectors).
    # Delta is multiplied by direction norm for metric density integration.
    def tensor(fr):
        o=np.concatenate([np.repeat(f["origin"][None],len(f["depth"]),axis=0) for f in fr])
        d=np.concatenate([f["directions"] for f in fr])
        z=np.concatenate([f["depth"] for f in fr])
        c=np.concatenate([f["rgb"] for f in fr])
        return tuple(torch.tensor(a,dtype=torch.float32) for a in (o,d,z,c))
    tr=tensor(train);te=tensor(test);center=torch.tensor(np.concatenate([f["points"] for f in train]).mean(0),dtype=torch.float32)
    bins=torch.linspace(.1,5.,48)
    def render(model,o,d):
        p=(o[:,None]+d[:,None]*bins[None,:,None]-center)/2.
        rgb,sigma=model(p)
        ds=(bins[1]-bins[0])*torch.linalg.vector_norm(d,dim=-1)
        alpha=1-torch.exp(-sigma*ds[:,None])
        trans=torch.cumprod(torch.cat([torch.ones_like(alpha[:,:1]),1-alpha+1e-8],1),1)[:,:-1]
        weight=alpha*trans
        return (weight[:,:,None]*rgb).sum(1),(weight*bins).sum(1)+(1-weight.sum(1))*bins[-1]
    result=[]
    rng=np.random.default_rng(2026)
    # Frozen held-out ray sample, evaluation never trains or tunes on test.
    ti=rng.choice(len(te[0]),min(4096,len(te[0])),replace=False)
    for seed in (2026,2027):
        torch.manual_seed(seed);g=np.random.default_rng(seed)
        model=Field();opt=torch.optim.Adam(model.parameters(),lr=.002)
        history=[]
        for step in range(500):
            ix=g.choice(len(tr[0]),96,replace=False)
            o,d,z,c=(x[ix] for x in tr)
            model.train();rgb,depth=render(model,o,d)
            loss=(rgb-c).square().mean()+.25*torch.nn.functional.smooth_l1_loss(depth,z)
            if not torch.isfinite(loss):
                raise ValueError("Nonfinite radiance field training loss")
            opt.zero_grad();loss.backward();opt.step()
            if step%50==0 or step==499:history.append(loss.item())
        model.eval();pred=[];truth=[];std=[]
        with torch.no_grad():
            for i in range(0,len(ti),96):
                o,d,z,c=(x[ti[i:i+96]] for x in te)
                rgb,depth=render(model,o,d)
                model.train()
                samples=torch.stack([render(model,o,d)[0] for _ in range(6)])
                model.eval()
                pred.append(torch.cat([rgb,depth[:,None]],1).numpy())
                truth.append(torch.cat([c,z[:,None]],1).numpy())
                std.append(samples.std(0).mean(1).numpy())
        pred=np.concatenate(pred);truth=np.concatenate(truth);std=np.concatenate(std)
        if not all(np.isfinite(x).all() for x in (pred,truth,std)):
            raise ValueError("Nonfinite held-out radiance field output")
        err=np.mean((pred[:,:3]-truth[:,:3])**2,axis=1)
        mse=float(np.mean(err))
        # Descriptive correlation only; MC dropout not calibrated probability.
        corr=float(np.corrcoef(std,err)[0,1]) if std.std()>1e-12 and err.std()>1e-12 else None
        base_rgb=tr[3].mean(0).numpy()
        result.append(dict(seed=seed,training_loss=history,test_rays=len(ti),rgb_mse=mse,psnr_db=-10*math.log10(max(mse,1e-12)),constant_color_mse=float(np.mean((truth[:,:3]-base_rgb)**2)),depth_rmse_m=float(np.sqrt(np.mean((pred[:,3]-truth[:,3])**2))),dropout_error_correlation=corr))
        torch.save(dict(state_dict=model.state_dict(),center=center,bins=bins,seed=seed),out/f"c24_trained_field_{seed}.pt")
    return dict(scope="actual small depth-supervised volumetric radiance field trained on recorded RGB-D; no full NeRF SLAM or uncertainty calibration claim",train_rays=len(tr[0]),heldout_rays=len(te[0]),seeds=result)

def main():
    import torch
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("root",type=Path);p.add_argument("--archive",required=True,type=Path);p.add_argument("--out",required=True,type=Path);a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True);torch.set_num_threads(2)
    fs,cal=frames(a.root)
    # Held-out contiguous final block; skip the immediately preceding frame.
    n=int(.75*len(fs));train=fs[:n-1];test=fs[n:]
    manifest=[{k:v for k,v in f.items() if k not in ("origin","directions","depth","rgb","points")} for f in fs]
    report=dict(source="TUM RGB-D freiburg1_xyz (real Kinect recording)",archive_sha256=sha(a.archive),archive_bytes=a.archive.stat().st_size,calibration=cal,frame_manifest=manifest,train_frames=len(train),test_frames=len(test),heldout_policy="chronological final block, one selected frame gap, one scene only",C23=gaussian(train,test,a.out),C24=nerf(train,test,a.out),physical_robot_trials=0)
    (a.out/"report.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    print("AUTHENTIC_RGBD_RESULT "+json.dumps({k:v for k,v in report.items() if k!="frame_manifest"},allow_nan=False),flush=True)

if __name__=="__main__":main()
