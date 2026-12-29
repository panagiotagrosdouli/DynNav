"""Bidirectional site holdout. Example: python transfer.py map.zip intel.pgm"""
import hashlib
import json
import random
import sys
import time
import zipfile
from collections import defaultdict
from heapq import heappop, heappush
from pathlib import Path

import numpy as np
from atlas import distances, man, neighbors, search
from PIL import Image
from scipy.ndimage import label
from sklearn.neural_network import MLPRegressor


def component(mask):
    h,w = np.array(mask.shape)//5
    a,_ = label(mask[:5*h,:5*w].reshape(h,5,w,5).all((1,3)))
    return sorted(map(tuple,np.argwhere(a==np.bincount(a.ravel())[1:].argmax()+1).tolist()))


def features(p,g,nodes):
    return [abs(p[0]-g[0])/100, abs(p[1]-g[1])/100,
            sum(q not in nodes for q in neighbors(p))/4,
            sum(q not in nodes for q in neighbors(g))/4]


def fit(cells,seed):
    nodes = set(cells)
    rng = random.Random(seed)
    X,Y = [],[]
    for goal in rng.sample(cells,16):
        d = distances(nodes,goal)
        for p in rng.sample(cells,256):
            X.append(features(p,goal,nodes))
            Y.append((d[p]-man(p,goal))/100)
    model = MLPRegressor(hidden_layer_sizes=(16,),random_state=seed,max_iter=150).fit(X,Y)
    return dict(loss=model.loss_curve_,params=[v.tolist() for v in
                (model.coefs_[0],model.intercepts_[0],model.coefs_[1].ravel(),model.intercepts_[1])])


def plateau(nodes,s,g,landmarks,params=None):
    begin = time.perf_counter()
    keys, buckets, cache, best = [],defaultdict(list),{},{}
    batches = expanded = hits = 0

    def add(p,cost):
        best[p]=cost
        h=max([man(p,g)]+[abs(d[g]-d[p]) for d in landmarks])
        key=(cost+h,h)
        if not buckets[key]:
            heappush(keys,key)
        buckets[key].append(p)

    add(s,0)
    while keys:
        f,h=key=keys[0]
        group=buckets[key]
        cost=f-h
        if params is not None and len(group)>1:
            missing=[p for p in group if p not in cache]
            hits+=len(group)-len(missing)
            if missing:
                x=np.array([features(p,g,nodes) for p in missing])
                a,b,c,d=params
                cache.update(zip(missing,np.maximum(x@a+b,0)@c+d, strict=False))
                batches+=1
            j=min(range(len(group)),key=lambda i:(cache[group[i]],group[i]))
        else:
            j=0
        p=group.pop(j)
        if not group:
            heappop(keys)
            del buckets[key]
        if best[p]!=cost:
            continue
        if p==g:
            return dict(cost=cost,expanded=expanded,batches=batches,scored=len(cache),
                        reused=hits,ms=1000*(time.perf_counter()-begin))
        expanded+=1
        for q in neighbors(p):
            if q in nodes and best.get(q,float('inf'))>cost+1:
                add(q,cost+1)
    raise RuntimeError('unreachable')


if __name__=='__main__':
    paths=[Path(p) for p in sys.argv[1:]]
    digests=[hashlib.sha256(p.read_bytes()).hexdigest() for p in paths]
    if digests!=['941f96bf90d7d89dddf76fb4864f45212318d39f2b4f1220318786e53f48f6b0',
                 '8f1a06a0792527a1a28fc22bdff25c269a66abfc8361dda4a6895489be11d57c']:
        raise ValueError('input digest mismatch')
    maps=[component(np.asarray(Image.open(zipfile.ZipFile(paths[0]).open('map_office.png')))>255*.804),
          component(np.asarray(Image.open(paths[1]))==254)]
    runs=[]
    for src,dst in [(0,1),(1,0)]:
        cells=maps[dst]
        nodes=set(cells)
        for seed in [11,22,33]:
            model=fit(maps[src],seed)
            params=list(map(np.asarray,model['params']))
            pts=random.Random(seed+100).sample(cells,20)
            landmarks=[distances(nodes,p) for p in pts[:4]]
            rows=[]
            for s,g in zip(pts[4::2],pts[5::2], strict=False):
                row={m:search(nodes,s,g,m,landmarks)[1] for m in ['dijkstra','astar','alt']}
                row['fifo']=plateau(nodes,s,g,landmarks)
                row['mlp']=plateau(nodes,s,g,landmarks,params)
                if len({v['cost'] for v in row.values()})!=1:
                    raise RuntimeError('Dijkstra cost mismatch')
                rows.append(row)
            runs.append(dict(train=['Bonn','IntelX'][src],seed=seed,points=pts,model=model,rows=rows))
    Path('transfer.json').write_text(json.dumps(dict(digests=digests,runs=runs),indent=1,allow_nan=False)+'\n')
