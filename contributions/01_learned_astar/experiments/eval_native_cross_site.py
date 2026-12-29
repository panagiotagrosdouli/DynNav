"""C01 original HeuristicNet on pinned preprocessed LiDAR map reconstructions."""
import argparse
import hashlib
import heapq
import json
import math
import platform
import sys
import time
from collections import defaultdict, deque
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'code'))
from learned_heuristic import HeuristicNet  # noqa: E402

SITES = (
    ('Intel Research Lab', 'intel.json', '3017aff0d227860e611cff1370e3d43d3d2488be', (273, 310), 14500, '6e525e5ea603d262d292aaf95e57e9f66798c3979cb877d2069cbb1416c282ff'),
    ('MIT CSAIL', 'csail.json', '70e4652a40b1f28e9f2f221b98655bdeafefc587', (214, 224), 16514, 'd19180bff47c45353c2d8eefd13c3cbdbf9ca7bafd9ac0a31ac7680e0fb9d813'),
)


def trace(x, y, X, Y):
    dx, dy = abs(X-x), -abs(Y-y)
    sx, sy = (1 if x<X else -1), (1 if y<Y else -1)
    err = dx+dy
    while True:
        yield x, y
        if (x,y)==(X,Y):
            return
        e = 2*err
        if e>=dy:
            err+=dy
            x+=sx
        if e<=dx:
            err+=dx
            y+=sy


def reconstruct(path, blob):
    raw = path.read_bytes()
    if hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()!=blob:
        raise ValueError('source blob mismatch')
    votes = defaultdict(lambda: [0,0])
    for _, s in sorted(json.loads(raw)['map'].items(), key=lambda p: float(p[0])):
        x,y = math.floor(s['x']/.25),math.floor(s['y']/.25)
        obs = {}
        for i in range(0,len(s['range']),2):
            r=s['range'][i]
            if not math.isfinite(r):
                raise ValueError('nonfinite range')
            if r<=.05:
                continue
            a=s['theta']-math.pi/2+math.pi*i/(len(s['range'])-1)
            X=math.floor((s['x']+min(r,8)*math.cos(a))/.25)
            Y=math.floor((s['y']+min(r,8)*math.sin(a))/.25)
            for k in trace(x,y,X,Y):
                hit=int(k==(X,Y) and r<8)
                if hit or k not in obs:
                    obs[k]=hit
        for k,v in obs.items():
            votes[k][v]+=1
    pts=[k for k,(f,o) in votes.items() if f+o>=3 and (o+1)/(f+o+2)<=.35]
    xs,ys=zip(*pts, strict=False)
    grid=np.zeros((max(ys)-min(ys)+3,max(xs)-min(xs)+3),dtype=np.uint8)
    for x,y in pts:
        grid[y-min(ys)+1,x-min(xs)+1]=1
    return grid


class Grid:
    def __init__(self,g):
        self.g=g
        self.h,self.w=g.shape
        self.n=g.size
        self.free=np.flatnonzero(g.ravel()).tolist()
        self.nb={}
        self.static=np.zeros((self.n,6),np.float32)
        for u in self.free:
            y,x=divmod(u,self.w)
            self.nb[u]=[Y*self.w+X for X,Y in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)) if 0<=X<self.w and 0<=Y<self.h and g[Y,X]]
            win=g[max(0,y-1):y+2,max(0,x-1):x+2]
            occ=float(np.mean(win==0))
            self.static[u]=len(self.nb[u]),4-len(self.nb[u]),occ,float(occ>0),x/(self.w-1),y/(self.h-1)
        remaining=set(self.free)
        self.largest=[]
        while remaining:
            u=min(remaining)
            q=list(self.bfs(u))
            remaining.difference_update(q)
            if len(q)>len(self.largest):
                self.largest=q
        self.largest.sort()

    def bfs(self,t):
        d={t:0}
        q=deque([t])
        while q:
            u=q.popleft()
            for v in self.nb[u]:
                if v not in d:
                    d[v]=d[u]+1
                    q.append(v)
        return d

    def features(self,us,t):
        us=np.asarray(us,dtype=np.int64)
        dy=t//self.w-us//self.w
        dx=t%self.w-us%self.w
        a,b=np.abs(dx),np.abs(dy)
        return np.column_stack((dx,dy,np.hypot(dx,dy),a+b,np.maximum(a,b),self.static[us])).astype(np.float32)

    def search(self,s,t,mode,pred=None):
        def offer(u,c):
            h=abs(t%self.w-u%self.w)+abs(t//self.w-u//self.w)
            p=max(0.,float(pred[u])) if pred is not None else h
            return c+(p if mode=='raw' else h), p if mode=='tie' else h,u,c
        d={s:0}
        heap=[offer(s,0)]
        expanded=0
        while heap:
            _,_,u,c=heapq.heappop(heap)
            if d[u]!=c:
                continue
            expanded+=1
            if u==t:
                return c,expanded
            for v in self.nb[u]:
                if c+1<d.get(v,math.inf):
                    d[v]=c+1
                    heapq.heappush(heap,offer(v,c+1))
        raise RuntimeError('unreachable')


def run(grids,out):
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    folds=[]
    for i,train in enumerate(grids):
        test=grids[1-i]
        rng=np.random.default_rng(601+i)
        X,Y=[],[]
        for t in rng.choice(train.largest,20,replace=False).tolist():
            d=train.bfs(t)
            us=rng.choice(sorted(d),64,replace=False).tolist()
            X.append(train.features(us,t))
            Y.extend(d[u] for u in us)
        x=torch.tensor(np.concatenate(X))
        y=torch.tensor(Y,dtype=torch.float32).reshape(-1,1)
        torch.manual_seed(900+i)
        model=HeuristicNet(input_dim=11)
        opt=torch.optim.Adam(model.parameters(),lr=.001)
        loss=[]
        for _ in range(20):
            total=0.
            for ids in torch.randperm(len(x)).split(128):
                opt.zero_grad()
                err=((model(x[ids])-y[ids])/100).square().mean()
                err.backward()
                opt.step()
                total+=float(err.detach())*len(ids)
            loss.append(total/len(x))
        checkpoint=out/f'fold{i}.pt'
        torch.save(model.state_dict(),checkpoint)
        model=HeuristicNet(input_dim=11)
        model.load_state_dict(torch.load(checkpoint,map_location='cpu',weights_only=True))
        model.eval()
        rows=[]
        for t in rng.choice(test.largest,12,replace=False).tolist():
            oracle=test.bfs(t)
            candidates=sorted(u for u,d in oracle.items() if d>=12)
            for s in rng.choice(candidates,4,replace=False).tolist():
                row={'start':s,'goal':t,'oracle':oracle[s]}
                for mode in ('manhattan','raw','tie'):
                    begin=time.perf_counter_ns()
                    pred=None
                    if mode!='manhattan':
                        pred=np.zeros(test.n,np.float32)
                        with torch.inference_mode():
                            pred[test.free]=model(torch.from_numpy(test.features(test.free,t))).numpy().ravel()
                    c,e=test.search(s,t,mode,pred)
                    ms=(time.perf_counter_ns()-begin)/1e6
                    if mode!='raw' and c!=oracle[s]:
                        raise AssertionError('optimality violation')
                    row[mode]={'cost':c,'expansions':e,'ms':ms}
                rows.append(row)
        summary={m:{'mean_expansions':float(np.mean([r[m]['expansions'] for r in rows])), 'mean_ms':float(np.mean([r[m]['ms'] for r in rows])), 'median_ms':float(np.median([r[m]['ms'] for r in rows])), 'suboptimal':sum(r[m]['cost']!=r['oracle'] for r in rows)} for m in ('manhattan','raw','tie')}
        folds.append({'train':SITES[i][0],'test':SITES[1-i][0],'training_rows':len(x),'test_queries':len(rows),'loss':loss,'checkpoint_sha256':hashlib.sha256(checkpoint.read_bytes()).hexdigest(),'summary':summary,'trials':rows})
    return {'protocol':'original C01 11-64-64-1 HeuristicNet; raw original 11 features; Adam 20 epochs; two independent site folds; exact BFS; per-query wall clock includes full-grid batched inference for learned variants; single CPU thread; generated queries not physical trajectories','torch':torch.__version__,'python':platform.python_version(),'cpu':platform.machine(),'folds':folds,'physical_trials':0}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    inputs=p.add_mutually_exclusive_group(required=True)
    inputs.add_argument('--source-dir',type=Path,help='directory containing pinned intel.json and csail.json')
    inputs.add_argument('--grid-dir',type=Path,help='verified derived grid .npy files (map0.npy, map1.npy)')
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    grids=[]
    for i,(_,filename,blob,shape,count,digest) in enumerate(SITES):
        g=reconstruct(args.source_dir/filename,blob) if args.source_dir else np.load(args.grid_dir/f'map{i}.npy',allow_pickle=False)
        if g.dtype!=np.uint8 or g.shape!=shape or int(g.sum())!=count or hashlib.sha256(g.tobytes()).hexdigest()!=digest:
            raise ValueError('derived grid mismatch')
        grids.append(Grid(g))
    report=run(grids,args.out)
    report['input_mode']='pinned source reconstruction' if args.source_dir else 'verified derived grid'
    (args.out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps([f['summary'] for f in report['folds']],indent=2))


if __name__=='__main__':
    main()
