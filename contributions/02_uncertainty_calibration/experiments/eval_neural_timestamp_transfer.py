"""Train on Dataset1 only; frozen evaluation on real sessions 2/3."""
import json
import sys
from pathlib import Path

import numpy as np
import torch
from torch import nn


def windows(g,o,h):
    """Match the connector's chronological extraction; actual endpoint duration."""
    for a,n in ((g,4),(o,3)):
        if a.shape[1]!=n or len(a)<2 or not np.isfinite(a).all() or np.any(np.diff(a[:,0])<0):
            raise ValueError("Invalid source rows")
    rows=[]; gi=0; oi=-1
    def near(t):
        nonlocal gi
        while gi+1<len(g) and abs(g[gi+1,0]-t)<=abs(g[gi,0]-t): gi+=1
        return g[gi]
    start=int(np.ceil(max(g[0,0],o[0,0]))); end=int(np.floor(min(g[-1,0],o[-1,0])))
    a=near(start)
    for t in range(start,end-h+1,h):
        b=near(t+h)
        while oi+1<len(o) and o[oi+1,0]<=a[0]: oi+=1
        if oi>=0 and abs(a[0]-t)<=.05 and abs(b[0]-t-h)<=.05 and a[0]-o[oi,0]<=.1 and b[0]>a[0]:
            _,v,w=o[oi]; dt=b[0]-a[0]; z=w*dt/2
            dist=v*dt*(1 if z==0 else np.sin(z)/z); theta=a[3]+z
            rows.append([abs(v),abs(w),np.hypot(b[1]-a[1]-dist*np.cos(theta),b[2]-a[2]-dist*np.sin(theta)),a[0],b[0]])
        a=b
    return np.asarray(rows)


root,out=map(Path,sys.argv[1:])
R=Path(__file__).resolve().parent.parent/'results'
m=json.loads((R/'mrclam_three_way_uncertainty.json').read_text())
p=json.loads((R/'c02_external_session_protocol_2026-12-13.json').read_text())
torch.set_num_threads(1)
torch.set_num_interop_threads(1)
torch.use_deterministic_algorithms(True)
def data(session,robot,h):
    paths=[x['path'] for x in m['source_files'][2*(robot-1):2*robot]] if session==1 else [x['paths'][0] for x in p['sources'] if x['session']==session and x['robot']==robot]
    return windows(*[np.loadtxt(root/x) for x in paths],h)
def q(x):
    return float(np.sort(x)[min(len(x)-1,int(np.ceil((len(x)+1)*.95))-1)])
results=[]
for h in (1,3):
    train=np.concatenate([data(1,r,h) for r in (1,2,3)])
    cal=np.concatenate([data(1,r,h) for r in (4,5)])
    mu=train[:,:2].mean(0); sd=np.maximum(train[:,:2].std(0),1e-6)
    ys=max(train[:,2].std(),1e-6)
    def x(a): return torch.tensor((a[:,:2]-mu)/sd,dtype=torch.float32)
    torch.manual_seed(20261224+h)
    model=nn.Sequential(nn.Linear(2,64),nn.ReLU(),nn.Linear(64,64),nn.ReLU(),nn.Linear(64,1))
    opt=torch.optim.Adam(model.parameters(),lr=.001)
    xx=x(train); yy=torch.tensor(train[:,2]/ys,dtype=torch.float32)
    for _epoch in range(60):
        for ix in torch.randperm(len(train)).split(128):
            z=model(xx[ix]).flatten().clamp(-7,5)
            loss=(2*z+.5*yy[ix].square()*torch.exp(-2*z)).mean()
            assert torch.isfinite(loss)
            opt.zero_grad();loss.backward();opt.step()
    def sigma(a):
        with torch.no_grad(): return model(x(a)).flatten().clamp(-7,5).exp().numpy()*ys
    qc=q(cal[:,2]/sigma(cal)); fixed=q(cal[:,2])
    def adaptive(err,scale,delay,floor,times):
        history=[]; next_i=0; alpha=.05; radii=[]
        scores=err/scale
        for i in range(len(err)):
            while next_i<i and times[next_i,1]+delay<=times[i,0]:
                alpha=float(np.clip(alpha+.005*(.05-float(err[next_i]>radii[next_i])),.005,.2))
                history.append(scores[next_i]);history=history[-128:];next_i+=1
            k=int(np.ceil((len(history)+1)*(1-alpha)))-1
            quant=qc if len(history)<32 else (sorted(history)[k] if k<len(history) else max(qc,max(history)))
            radii.append(max(quant*scale[i],floor*fixed))
        return np.asarray(radii)
    for session in (2,3):
        for robot in range(1,6):
            a=data(session,robot,h); err=a[:,2]
            scale=sigma(a)
            methods=[('fixed',np.full(len(a),fixed)),('heteroscedastic',qc*scale)]
            for delay in (0,5,30):
                for floor in (0,.6,.8):
                    b=adaptive(err,scale,delay,floor,a[:,3:5])
                    mid=len(err)//2; mutated=err.copy();mutated[mid:]+=100
                    assert np.array_equal(b[:mid],adaptive(mutated,scale,delay,floor,a[:,3:5])[:mid])
                    methods.append((f'neural_adaptive_d{delay}_f{floor}',b))
            for method,b in methods:
                assert np.isfinite(b).all()
                miss=err>b; streak=0; maximum=0
                for v in miss:
                    streak=streak+1 if v else 0;maximum=max(maximum,streak)
                local=1-np.convolve(miss.astype(float),np.ones(60)/60,mode='valid')
                row=dict(min_local_coverage=float(local.min()),local_below_90=float(np.mean(local<.9-1e-12)),max_miss_streak=maximum,session=session,robot=robot,h=h,method=method,n=len(a),coverage=float(np.mean(err<=b)),radius=float(b.mean()))
                results.append(row);print(json.dumps(row))
out.write_text(json.dumps(results,indent=2,allow_nan=False))
