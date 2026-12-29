"""C01 same-goal cache experiment on verified real-map grids, native PyTorch."""
import argparse
import hashlib
import json
import platform
import time
from pathlib import Path

import numpy as np
import torch
from eval_native_cross_site import SITES, Grid, HeuristicNet


def run(grids, repeats=5):
    if repeats<1: raise ValueError('repeats must be positive')
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    folds=[]
    for i,train in enumerate(grids):
        test=grids[1-i]
        rng=np.random.default_rng(601+i)
        X,Y=[],[]
        for t in rng.choice(train.largest,20,replace=False).tolist():
            d=train.bfs(t); us=rng.choice(sorted(d),64,replace=False).tolist()
            X.append(train.features(us,t)); Y.extend(d[u] for u in us)
        x=torch.tensor(np.concatenate(X)); y=torch.tensor(Y,dtype=torch.float32).reshape(-1,1)
        torch.manual_seed(900+i)
        model=HeuristicNet(input_dim=11); opt=torch.optim.Adam(model.parameters(),lr=.001)
        for _ in range(20):
            for ids in torch.randperm(len(x)).split(128):
                opt.zero_grad(); err=((model(x[ids])-y[ids])/100).square().mean(); err.backward(); opt.step()
        model.eval()
        def predict(t):
            pred=np.zeros(test.n,np.float32)
            with torch.inference_mode():
                pred[test.free]=model(torch.from_numpy(test.features(test.free,t))).numpy().ravel()
            return pred
        groups=[]; rows=[]
        goals=rng.choice(test.largest,12,replace=False).tolist()
        # Warm up operators outside the timed sections. No test-label fitting.
        predict(goals[0])
        for t in goals:
            oracle=test.bfs(t); candidates=sorted(u for u,d in oracle.items() if d>=12)
            starts=rng.choice(candidates,4,replace=False).tolist()
            expected={s:(test.search(s,t,'manhattan'),test.search(s,t,'tie',predict(t))) for s in starts}
            assert all(a[0]==b[0]==oracle[s] for s,(a,b) in expected.items())
            rows.extend([{'fold':i,'start':s,'goal':t,'oracle':oracle[s],'manhattan_expansions':expected[s][0][1],'tie_expansions':expected[s][1][1]} for s in starts])
            elapsed={k:[] for k in ('manhattan','uncached_tie','cached_tie','warm_tie')}
            for rep in range(repeats):
                # Rotate methods to reduce fixed-order timing bias; each cached group includes one cold inference.
                modes=['manhattan','uncached_tie','cached_tie']; modes=modes[rep%3:]+modes[:rep%3]
                for mode in modes:
                    begin=time.perf_counter_ns(); pred=predict(t) if mode=='cached_tie' else None
                    search_begin=time.perf_counter_ns()
                    for s in starts:
                        if mode=='uncached_tie': pred=predict(t)
                        res=test.search(s,t,'manhattan' if mode=='manhattan' else 'tie',pred)
                        if res!=expected[s][0 if mode=='manhattan' else 1]: raise AssertionError('cache changed search')
                    end=time.perf_counter_ns()
                    elapsed[mode].append((end-begin)/1e6)
                    if mode=='cached_tie': elapsed['warm_tie'].append((end-search_begin)/1e6)
            groups.append({'goal':t,'starts':starts,'group_ms':elapsed})
        summary={}
        for m in groups[0]['group_ms']:
            values=np.array([v/4 for g in groups for v in g['group_ms'][m]])
            summary[m]={'mean_ms_per_query':float(values.mean()),'median_group_average_ms':float(np.median(values)),'p95_group_average_ms':float(np.percentile(values,95))}
        folds.append({'train':SITES[i][0],'test':SITES[1-i][0],'queries':len(rows),'groups':groups,'rows':rows,'summary':summary})
    return {'protocol':'Same original 11-feature architecture, training seeds and 96 BFS-labelled queries; five rotated repetitions per 4-start goal group by default. Cache scoped to immutable map/model and one goal; cold cost included once per group. Warm cost excludes that inference. CPU-only, one thread; no physical trajectories. Derived maps verified against original SHA-256 values.', 'repeats':repeats,'torch':torch.__version__,'python':platform.python_version(),'cpu':platform.machine(),'folds':folds}


def main():
    p=argparse.ArgumentParser(description=__doc__); inp=p.add_mutually_exclusive_group(required=True); inp.add_argument('--grid-dir',type=Path); inp.add_argument('--source-dir',type=Path); p.add_argument('--out',type=Path,required=True); p.add_argument('--repeats',type=int,default=5); args=p.parse_args()
    grids=[]
    for i,(_,filename,blob,shape,count,digest) in enumerate(SITES):
        if args.source_dir:
            from eval_native_cross_site import reconstruct
            g=reconstruct(args.source_dir/filename,blob)
        else: g=np.load(args.grid_dir/f'map{i}.npy',allow_pickle=False)
        if g.dtype!=np.uint8 or g.shape!=shape or int(g.sum())!=count or hashlib.sha256(g.tobytes()).hexdigest()!=digest: raise ValueError('derived grid mismatch')
        grids.append(Grid(g))
    report=run(grids,args.repeats); report['input_mode']='pinned source reconstruction' if args.source_dir else 'verified derived grid'
    args.out.parent.mkdir(parents=True,exist_ok=True); args.out.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps([{k:f[k] for k in ('train','test','queries','summary')} for f in report['folds']],indent=2))

if __name__=='__main__': main()
