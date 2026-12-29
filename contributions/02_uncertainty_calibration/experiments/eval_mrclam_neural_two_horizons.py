"""Native two-horizon pilot with matched log-linear baseline."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import torch
from torch import nn

CHECKSUMS={1:[537245533,555102708,171512391,355889970,736379666],3:[51801025,360678447,984432289,686225227,305409604]}

def evaluate(packed,h,out):
    p=np.asarray(packed,dtype=np.int64).reshape(5,40,3)
    checks=(p.reshape(5,120)@np.arange(1,121)%1000000007).tolist()
    if checks!=CHECKSUMS[h]: raise ValueError('Transfer mismatch')
    groups=p/1e7; folds=[]
    torch.set_num_threads(1); torch.use_deterministic_algorithms(True)
    for i in range(5):
        c=(i+1)%5; ids=[j for j in range(5) if j not in (i,c)]
        train=np.concatenate(groups[ids]); cal,test=groups[c],groups[i]
        seed=2026+10*h+i; torch.manual_seed(seed)
        center=train[:,:2].mean(0); scale=np.maximum(train[:,:2].std(0),1e-8); ys=max(float(train[:,2].std()),1e-8)
        def inputs(rows): return torch.tensor((rows[:,:2]-center)/scale,dtype=torch.float32)
        model=nn.Sequential(nn.Linear(2,64),nn.ReLU(),nn.Dropout(.1),nn.Linear(64,64),nn.ReLU(),nn.Dropout(.1),nn.Linear(64,1))
        opt=torch.optim.Adam(model.parameters(),lr=1e-3); x=inputs(train); y=torch.tensor(train[:,2:3]/ys,dtype=torch.float32)
        model.train()
        for _ in range(100):
            for batch in torch.randperm(len(train)).split(128):
                opt.zero_grad(); loss=nn.functional.mse_loss(model(x[batch]),y[batch]); assert torch.isfinite(loss); loss.backward(); opt.step()
        def predict(rows,offset):
            torch.manual_seed(seed+offset); model.train()
            with torch.no_grad(): pp=torch.stack([model(inputs(rows)).flatten() for _ in range(32)])
            model.eval(); return np.maximum(0,pp.mean(0).numpy()*ys),np.maximum(pp.std(0,unbiased=False).numpy()*ys,.001)
        cm,cs=predict(cal,1000); tm,ts=predict(test,2000)
        def raw(rows): return np.column_stack((rows[:,:2],rows[:,0]*rows[:,1]))
        mu=raw(train).mean(0); sd=np.maximum(raw(train).std(0),1e-6)
        def feat(rows): return np.column_stack((np.ones(len(rows)),np.clip((raw(rows)-mu)/sd,-5,5)))
        xx=feat(train); beta=np.array([np.log(max(.001,np.sqrt(np.mean(train[:,2]**2)/2))),0.,0.,0.])
        for _ in range(400):
            z=xx@beta; sigma=np.exp(np.clip(z,-7,2)); grad=xx.T@((2-(train[:,2]/sigma)**2)*((z>-7)&(z<2)))/len(train); grad[1:]+=.02*beta[1:]; beta-=.005*np.clip(grad,-10,10)
        def sig(rows): return np.exp(np.clip(feat(rows)@beta,-7,2))
        def q(scores,level): return float(np.sort(scores)[int(np.ceil((len(scores)+1)*level))-1])
        levels={}
        for level in (.9,.95):
            bounds={'fixed':np.full(len(test),q(cal[:,2],level)), 'mc_dropout_calibrated':np.maximum(0,tm+q((cal[:,2]-cm)/cs,level)*ts),'additive_calibrated':np.maximum(0,tm+q(cal[:,2]-cm,level)), 'log_linear_calibrated':q(cal[:,2]/sig(cal),level)*sig(test)}
            levels[str(level)]={name:{'covered':int(np.sum(test[:,2]<=b)),'mean_radius_m':float(b.mean())} for name,b in bounds.items()}
        checkpoint=out/f'h{h}_robot{i+1}.pt'; torch.save({'model_state_dict':{'net.'+k:v for k,v in model.state_dict().items()},'normalization':{'center':center.tolist(),'scale':scale.tolist(),'target_scale':ys},'seed':seed},checkpoint)
        folds.append({'robot':i+1,'cal_robot':c+1,'train_robots':[j+1 for j in ids],'seed':seed,'n_train':120,'n_cal':40,'n_test':40,'levels':levels,'checkpoint_sha256':hashlib.sha256(checkpoint.read_bytes()).hexdigest()})
    return {'horizon_s':h,'transfer_checksums':checks,'folds':folds}

def main():
    out=Path(sys.argv[3]);out.mkdir(parents=True,exist_ok=True)
    results=[evaluate(np.loadtxt(sys.argv[j],delimiter=',',dtype=np.int64),h,out) for j,h in [(1,1),(2,3)]]
    (out/'report.json').write_text(json.dumps({'torch':torch.__version__,'numpy':np.__version__,'results':results},indent=2,allow_nan=False)+'\n')
if __name__=='__main__': main()
