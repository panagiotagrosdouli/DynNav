"""Full pinned-source 2/2/1 robot ablation; no systematic subsampling."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import torch
from torch import nn

METHODS = ['fixed', 'log_linear', 'additive', 'mc_dropout']

def quantile(scores, level):
    scores = np.asarray(scores)
    k = int(np.ceil((len(scores)+1)*level))
    if not 1 <= k <= len(scores) or not np.isfinite(scores).all():
        raise ValueError('Invalid or insufficient calibration scores')
    return float(np.sort(scores)[k-1])

def evaluate(groups, h, out):
    groups = [np.asarray(g, dtype=np.float64) for g in groups]
    if len(groups) != 5 or any(g.ndim != 2 or g.shape[1] != 3 or len(g) < 99 or
                              not np.isfinite(g).all() or (g < 0).any() for g in groups):
        raise ValueError('Invalid robot windows or insufficient 99% calibration size')
    folds = []
    for i in range(5):
        ci = [(i+1)%5,(i+2)%5]; ti = [(i+3)%5,(i+4)%5]
        if len(set([i]+ci+ti)) != 5:
            raise ValueError('Overlapping groups')
        train = np.concatenate([groups[j] for j in ti]); cal = np.concatenate([groups[j] for j in ci]); test = groups[i]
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
        for level in (.9,.95,.99):
            metrics = []
            for scores,loc,spread in specs:
                pooled = quantile(scores,level)
                by_group = [quantile(s,level) for s in np.split(scores,[len(groups[ci[0]])])]
                robust = max(by_group)
                bounds = [np.broadcast_to(np.maximum(0,loc+q*spread),(len(test),)) for q in (pooled,robust)]
                if robust < pooled or np.any(bounds[1] < bounds[0]) or not np.isfinite(bounds).all():
                    raise ValueError('Invalid max-group domination')
                metrics.append([pooled,*by_group,*[v for b in bounds for v in (int(np.sum(test[:,2]<=b)),float(b.mean()))]])
            levels[str(level)] = metrics
        checkpoint = out/f'h{h}_robot{i+1}.pt'
        torch.save({'model_state_dict':model.state_dict(),'center':center.tolist(),'scale':scale.tolist(),'target_scale':ys,'seed':seed,
                    'log_mu':mu.tolist(),'log_sd':sd.tolist(),'log_beta':beta.tolist()},checkpoint)
        folds.append({'test_robot':i+1,'train_robots':[j+1 for j in ti],'cal_robots':[j+1 for j in ci],
                      'seed':seed,'n_train':len(train),'n_cal':[len(groups[j]) for j in ci],'n_test':len(test),'levels':levels,'checkpoint_sha256':hashlib.sha256(checkpoint.read_bytes()).hexdigest()})
    return {'horizon_s':h,'robot_windows':[len(g) for g in groups],'folds':folds}

def main():
    from eval_mrclam_neural_pilot import windows
    from eval_mrclam_pytorch_drift import MANIFEST, load_source
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data-root',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--download',action='store_true')
    a = parser.parse_args()
    if a.out.exists() and any(a.out.iterdir()):
        raise ValueError('Output directory must be empty')
    a.out.mkdir(parents=True,exist_ok=True)
    manifest = json.loads(MANIFEST.read_text())
    sources = manifest['source_files']
    if len(sources) != 10: raise ValueError('Expected ten pinned source files')
    groups = {1:[],3:[]}
    for i in range(5):
        g,o = (load_source(a.data_root,s,manifest,a.download) for s in sources[2*i:2*i+2])
        for h in (1,3): groups[h].append(windows(g,o,h))
    expected = {1:[1471,1484,1481,1433,1482],3:[484,492,491,470,491]}
    if any([len(g) for g in groups[h]] != expected[h] for h in expected):
        raise ValueError('Full eligible-window count mismatch')
    torch.set_num_threads(1); torch.use_deterministic_algorithms(True)
    results = [evaluate(groups[h],h,a.out) for h in (1,3)]
    report = {'torch':torch.__version__,'numpy':np.__version__,'methods':METHODS,
              'source_commit':manifest['source_commit'],'source_git_blobs':[s['git_blob'] for s in sources],
              'metric_columns':['q_pooled','q_group_1','q_group_2','covered_pooled','mean_radius_pooled_m','covered_max','mean_radius_max_m'], 'results':results}
    (a.out/'report.json').write_text(json.dumps(report,separators=(',',':'),allow_nan=False)+'\n')

if __name__ == '__main__': main()
