"""Train on Dataset1 only; frozen evaluation on real sessions 2/3."""
import json
import sys
import time
from pathlib import Path

import numpy as np
import torch
from eval_mrclam_neural_pilot import windows
from torch import nn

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
    def fit(seed,drop):
        torch.manual_seed(seed)
        model=nn.Sequential(nn.Linear(2,64),nn.ReLU(),nn.Dropout(drop),nn.Linear(64,64),nn.ReLU(),nn.Dropout(drop),nn.Linear(64,1))
        opt=torch.optim.Adam(model.parameters(),lr=.001)
        xx=x(train); yy=torch.tensor(train[:,2]/ys,dtype=torch.float32)
        for _epoch in range(60):
            for ix in torch.randperm(len(train)).split(128):
                z=model(xx[ix]).flatten().clamp(-7,5)
                loss=(2*z+.5*yy[ix].square()*torch.exp(-2*z)).mean()
                assert torch.isfinite(loss)
                opt.zero_grad();loss.backward();opt.step()
        model.eval()
        return model
    models=[fit(20261224+h+i*100,0.) for i in range(5)]
    dropout=fit(20261224+h,.1)
    def scales(a):
        with torch.no_grad():
            pred=torch.stack([m(x(a)).flatten().clamp(-7,5).exp() for m in models])
            torch.manual_seed(20261224+h+999)
            dropout.train()
            mc=torch.stack([dropout(x(a)).flatten().clamp(-7,5).exp() for _ in range(32)])
            dropout.eval()
            return {'heteroscedastic':pred[0].numpy()*ys,'deep_ensemble':pred.square().mean(0).sqrt().numpy()*ys,'mc_dropout':mc.square().mean(0).sqrt().numpy()*ys}
    qc={k:q(cal[:,2]/v) for k,v in scales(cal).items()}
    groups=[data(1,r,h) for r in (4,5)]
    gq={k:max(q(g[:,2]/scales(g)[k]) for g in groups) for k in qc}
    fixed=q(cal[:,2])
    def latency(a):
        inp=x(a)
        def single(z): return models[0](z).clamp(-7,5).exp()*ys*gq['heteroscedastic']
        def ensemble(z): return torch.stack([m(z).clamp(-7,5).exp() for m in models]).square().mean(0).sqrt()*ys*gq['deep_ensemble']
        def mc(z):
            dropout.train()
            v=torch.stack([dropout(z).clamp(-7,5).exp() for _ in range(32)]).square().mean(0).sqrt()*ys*gq['mc_dropout']
            dropout.eval()
            return v
        funcs=[('fixed',lambda z:fixed),('heteroscedastic',single),('deep_ensemble',ensemble),('mc_dropout',mc)]
        samples={k:[] for k,_ in funcs}
        with torch.inference_mode():
            for k,f in funcs:
                for i in range(32): f(inp[i:i+1])
            for i in range(min(256,len(inp))):
                for k,f in funcs[i%4:]+funcs[:i%4]:
                    t=time.perf_counter_ns();f(inp[i:i+1]);samples[k].append(time.perf_counter_ns()-t)
        return {k:{'n':len(v),'median_ns':float(np.median(v)),'p95_ns':float(np.quantile(v,.95))} for k,v in samples.items()}

    for session in (2,3):
        for robot in range(1,6):
            a=data(session,robot,h); err=a[:,2]
            print(json.dumps(dict(kind='latency',session=session,robot=robot,h=h,metrics=latency(a))))
            for method,b in [('fixed',np.full(len(a),fixed))]+[(k,qc[k]*v) for k,v in scales(a).items()]+[(k+'_max_group',gq[k]*v) for k,v in scales(a).items()]:
                assert np.isfinite(b).all()
                miss=err>b
                local=1-np.convolve(miss.astype(float),np.ones(60)/60,mode='valid')
                row=dict(min_local_coverage=float(local.min()),local_below_90=float(np.mean(local<.9-1e-12)),session=session,robot=robot,h=h,method=method,n=len(a),coverage=float(np.mean(err<=b)),radius=float(b.mean()))
                results.append(row);print(json.dumps(row))
out.write_text(json.dumps(results,indent=2,allow_nan=False))
