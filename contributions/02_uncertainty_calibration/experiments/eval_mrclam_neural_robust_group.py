"""Matched 2/2/1 robot ablation on private C02.7 packed recorded-derived rows."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import torch
from torch import nn

CHECKS = {1: [537245533,555102708,171512391,355889970,736379666],
          3: [51801025,360678447,984432289,686225227,305409604]}
METHODS = ['fixed', 'log_linear', 'additive', 'mc_dropout']

def quantile(scores, level):
    scores = np.asarray(scores)
    k = int(np.ceil((len(scores)+1)*level))
    if not 1 <= k <= len(scores) or not np.isfinite(scores).all():
        raise ValueError('Invalid or insufficient calibration scores')
    return float(np.sort(scores)[k-1])

def evaluate(packed, h, out):
    p = np.asarray(packed, dtype=np.int64).reshape(5,40,3)
    checks = (p.reshape(5,120) @ np.arange(1,121) % 1000000007).tolist()
    if checks != CHECKS[h] or (p < 0).any():
        raise ValueError('Transfer mismatch')
    groups = p/1e7
    folds = []
    for i in range(5):
        ci = [(i+1)%5,(i+2)%5]; ti = [(i+3)%5,(i+4)%5]
        if len(set([i]+ci+ti)) != 5:
            raise ValueError('Overlapping groups')
        train = np.concatenate(groups[ti]); cal = np.concatenate(groups[ci]); test = groups[i]
        seed = 2026+10*h+i; torch.manual_seed(seed)
        center = train[:,:2].mean(0); scale = np.maximum(train[:,:2].std(0),1e-8)
        ys = max(float(train[:,2].std()),1e-8)
        def inputs(rows):
            return torch.tensor((rows[:,:2]-center)/scale,dtype=torch.float32)
        model = nn.Sequential(nn.Linear(2,64),nn.ReLU(),nn.Dropout(.1),nn.Linear(64,64),nn.ReLU(),nn.Dropout(.1),nn.Linear(64,1))
        opt = torch.optim.Adam(model.parameters(),lr=1e-3)
        x = inputs(train); y = torch.tensor(train[:,2:3]/ys,dtype=torch.float32)
        model.train()
        for _ in range(100):
            for batch in torch.randperm(len(train)).split(128):
                opt.zero_grad(); loss = nn.functional.mse_loss(model(x[batch]),y[batch])
                if not torch.isfinite(loss): raise ValueError('Nonfinite loss')
                loss.backward(); opt.step()
        def predict(rows, offset):
            torch.manual_seed(seed+offset); model.train()
            with torch.no_grad(): pp = torch.stack([model(inputs(rows)).flatten() for _ in range(32)])
            model.eval()
            return np.maximum(0,pp.mean(0).numpy()*ys),np.maximum(pp.std(0,unbiased=False).numpy()*ys,.001)
        cm,cs = predict(cal,1000); tm,ts = predict(test,2000)
        def raw(rows): return np.column_stack((rows[:,:2],rows[:,0]*rows[:,1]))
        mu = raw(train).mean(0); sd = np.maximum(raw(train).std(0),1e-6)
        def feat(rows): return np.column_stack((np.ones(len(rows)),np.clip((raw(rows)-mu)/sd,-5,5)))
        xx = feat(train); beta = np.array([np.log(max(.001,np.sqrt(np.mean(train[:,2]**2)/2))),0.,0.,0.])
        for _ in range(400):
            z = xx@beta; sigma = np.exp(np.clip(z,-7,2))
            grad = xx.T@((2-(train[:,2]/sigma)**2)*((z>-7)&(z<2)))/len(train)
            grad[1:] += .02*beta[1:]; beta -= .005*np.clip(grad,-10,10)
        def sig(rows): return np.exp(np.clip(feat(rows)@beta,-7,2))
        specs = [(cal[:,2],0,1),(cal[:,2]/sig(cal),0,sig(test)),
                 (cal[:,2]-cm,tm,1),((cal[:,2]-cm)/cs,tm,ts)]
        levels = {}
        for level in (.9,.95):
            metrics = []
            for scores,loc,spread in specs:
                pooled = quantile(scores,level)
                by_group = [quantile(s,level) for s in np.split(scores,2)]
                robust = max(by_group)
                bounds = [np.broadcast_to(np.maximum(0,loc+q*spread),(len(test),)) for q in (pooled,robust)]
                if robust < pooled or np.any(bounds[1] < bounds[0]) or not np.isfinite(bounds).all():
                    raise ValueError('Invalid max-group domination')
                metrics.append([pooled,*by_group,*[v for b in bounds for v in (int(np.sum(test[:,2]<=b)),float(b.mean()))]])
            levels[str(level)] = metrics
        checkpoint = out/f'h{h}_robot{i+1}.pt'
        torch.save({'model_state_dict':model.state_dict(),'center':center.tolist(),'scale':scale.tolist(),'target_scale':ys,'seed':seed},checkpoint)
        folds.append({'test_robot':i+1,'train_robots':[j+1 for j in ti],'cal_robots':[j+1 for j in ci],
                      'seed':seed,'levels':levels,'checkpoint_sha256':hashlib.sha256(checkpoint.read_bytes()).hexdigest()})
    return {'horizon_s':h,'transfer_checksums':checks,'folds':folds}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('packed1',type=Path); parser.add_argument('packed3',type=Path); parser.add_argument('out',type=Path)
    a = parser.parse_args(); a.out.mkdir(parents=True,exist_ok=True)
    torch.set_num_threads(1); torch.use_deterministic_algorithms(True)
    results = [evaluate(np.loadtxt(f,delimiter=',',dtype=np.int64),h,a.out) for h,f in [(1,a.packed1),(3,a.packed3)]]
    report = {'torch':torch.__version__,'numpy':np.__version__,'methods':METHODS,'n_train':80,'n_cal_per_group':40,'n_test':40,
              'metric_columns':['q_pooled','q_group_1','q_group_2','covered_pooled','mean_radius_pooled_m','covered_max','mean_radius_max_m'], 'results':results}
    (a.out/'report.json').write_text(json.dumps(report,separators=(',',':'),allow_nan=False)+'\n')

if __name__ == '__main__': main()
