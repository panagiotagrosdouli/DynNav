"""Native recorded-data CPU pilot, 40 systematic windows per robot."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import torch
from eval_mrclam_pytorch_drift import MANIFEST, load_source
from torch import nn

CHECKSUMS=[537245533,555102708,171512391,355889970,736379666]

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
            rows.append([abs(v),abs(w),np.hypot(b[1]-a[1]-dist*np.cos(theta),b[2]-a[2]-dist*np.sin(theta))])
        a=b
    return np.asarray(rows)

def train_pilot(packed,out):
    packed=np.asarray(packed,dtype=np.int64).reshape(5,40,3)
    checks=[int(np.dot(a.ravel(),np.arange(1,121))%1000000007) for a in packed]
    if checks!=CHECKSUMS: raise ValueError(f'Transfer mismatch: {checks}')
    groups=packed/1e7
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    folds=[]
    for i in range(5):
        c=(i+1)%5; ids=[j for j in range(5) if j not in (i,c)]
        train=np.concatenate(groups[ids]); cal,test=groups[c],groups[i]
        seed=2036+i; torch.manual_seed(seed)
        center=train[:,:2].mean(0); scale=np.maximum(train[:,:2].std(0),1e-8); ys=max(float(train[:,2].std()),1e-8)
        def inputs(rows): return torch.tensor((rows[:,:2]-center)/scale,dtype=torch.float32)
        model=nn.Sequential(nn.Linear(2,64),nn.ReLU(),nn.Dropout(.1),nn.Linear(64,64),nn.ReLU(),nn.Dropout(.1),nn.Linear(64,1))
        opt=torch.optim.Adam(model.parameters(),lr=1e-3); x=inputs(train); y=torch.tensor(train[:,2:3]/ys,dtype=torch.float32)
        model.train()
        for _ in range(100):
            for batch in torch.randperm(len(train)).split(128):
                opt.zero_grad(); loss=nn.functional.mse_loss(model(x[batch]),y[batch])
                if not torch.isfinite(loss): raise ValueError("Nonfinite loss")
                loss.backward(); opt.step()
        def predict(rows,offset):
            torch.manual_seed(seed+offset); model.train()
            with torch.no_grad(): p=torch.stack([model(inputs(rows)).flatten() for _ in range(32)])
            model.eval(); return np.maximum(0,p.mean(0).numpy()*ys),np.maximum(p.std(0,unbiased=False).numpy()*ys,.001)
        cm,cs=predict(cal,1000); tm,ts=predict(test,2000)
        def q(scores,level): return float(np.sort(scores)[int(np.ceil((len(scores)+1)*level))-1])
        levels={}
        for level in (.90,.95):
            bounds={'fixed':np.full(len(test),q(cal[:,2],level)), 'mc_dropout_calibrated':np.maximum(0,tm+q((cal[:,2]-cm)/cs,level)*ts),'additive_calibrated':np.maximum(0,tm+q(cal[:,2]-cm,level))}
            levels[str(level)]={name:{'covered':int(np.sum(test[:,2]<=b)),'mean_radius_m':float(b.mean())} for name,b in bounds.items()}
        checkpoint=out/f'pilot_robot{i+1}.pt'
        torch.save({'model_state_dict':{'net.'+k:v for k,v in model.state_dict().items()},'normalization':{'center':center.tolist(),'scale':scale.tolist(),'target_scale':ys},'seed':seed},checkpoint)
        folds.append({'test_robot':i+1,'cal_robot':c+1,'train_robots':[j+1 for j in ids],'seed':seed,'n_train':120,'n_cal':40,'n_test':40,'test_mae_m':float(np.abs(tm-test[:,2]).mean()),'levels':levels,'checkpoint_sha256':hashlib.sha256(checkpoint.read_bytes()).hexdigest()})
    report={'torch':torch.__version__,'numpy':np.__version__,'horizon_s':1,'transfer_checksums':checks,'folds':folds}
    (out/'report.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    source=p.add_mutually_exclusive_group(required=True)
    source.add_argument('--data-root',type=Path)
    source.add_argument('--packed',type=Path,help='Private transferred integer triples')
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--download',action='store_true')
    a=p.parse_args(); a.out.mkdir(parents=True,exist_ok=True)
    if a.packed: packed=np.loadtxt(a.packed,delimiter=',',dtype=np.int64)
    else:
        manifest=json.loads(MANIFEST.read_text()); packed=[]
        for i,expected in enumerate([1471,1484,1481,1433,1482]):
            g,o=(load_source(a.data_root,s,manifest,a.download) for s in manifest['source_files'][2*i:2*i+2])
            rows=windows(g,o,1)
            if len(rows)!=expected: raise ValueError('Window count mismatch')
            ix=np.floor((np.arange(40)+.5)*len(rows)/40).astype(int)
            packed.append(np.floor(rows[ix]*1e7+.5).astype(np.int64))
    print(json.dumps(train_pilot(packed,a.out)))

if __name__=='__main__': main()
