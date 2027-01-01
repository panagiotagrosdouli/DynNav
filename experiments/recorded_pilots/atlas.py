"""Exact four-connected planning. Neural scores break equal-f ties only."""
import random
from collections import deque
from heapq import heappop, heappush
from time import perf_counter

import numpy as np
from common import save, source
from PIL import Image
from scipy.ndimage import label
from sklearn.neural_network import MLPRegressor


def neighbors(p):
    x, y = p
    return ((x-1,y),(x+1,y),(x,y-1),(x,y+1))


def distances(nodes, goal):
    d = {goal: 0}
    queue = deque([goal])
    while queue:
        p = queue.popleft()
        for q in neighbors(p):
            if q in nodes and q not in d:
                d[q] = d[p]+1
                queue.append(q)
    return d


def man(p, g):
    return abs(p[0]-g[0])+abs(p[1]-g[1])


def features(p, g):
    return [v/200 for v in (*p,*g,man(p,g))]


def search(nodes, start, goal, method, landmarks=(), model=None):
    begin = perf_counter()
    costs = {start: 0}
    parent = {}
    queue = [(0,0,0,start)]
    expanded = calls = peak = 0
    while queue:
        peak = max(peak,len(queue))
        _,_,cost,p = heappop(queue)
        if costs[p] != cost:
            continue
        if p == goal:
            path = [p]
            while p != start:
                p = parent[p]
                path.append(p)
            return path[::-1], dict(cost=cost, expanded=expanded, peak_queue_entries=peak,
                                   neural_calls=calls, ms=1000*(perf_counter()-begin))
        expanded += 1
        for q in neighbors(p):
            if q not in nodes or costs.get(q,float('inf')) <= cost+1:
                continue
            costs[q], parent[q] = cost+1,p
            h = 0 if method == 'dijkstra' else man(q,goal)
            if method == 'alt':
                h = max([h]+[abs(d[q]-d[goal]) for d in landmarks])
            tie = h
            if method == 'learned':
                a,b,c,d = model
                hidden = [max(0,z+sum(x*w for x,w in zip(features(q,goal),weights, strict=False)))
                          for weights,z in zip(a,b, strict=False)]
                tie += 100*(sum(x*w for x,w in zip(hidden,c, strict=False))+d)
                calls += 1
            heappush(queue,(cost+1+h,tie,cost+1,q))
    raise ValueError('unreachable')


def main():
    archive, meta = source('https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/data/map_office.zip',
                           '941f96bf90d7d89dddf76fb4864f45212318d39f2b4f1220318786e53f48f6b0')
    im = np.asarray(Image.open(archive.open('map_office.png')))
    regions,_ = label((im.reshape(200,5,200,5)>255*(1-.196)).all(axis=(1,3)))
    cells = sorted(map(tuple,np.argwhere(regions == np.bincount(regions.ravel())[1:].argmax()+1).tolist()))
    nodes = set(cells)
    meta.update(cells=len(nodes), resolution_m=.25)
    runs = []
    for seed in [11,22,33]:
        rng = random.Random(seed)
        points = rng.sample(cells,60)
        landmarks = [distances(nodes,p) for p in points[:4]]
        def data(goals, rng=rng):
            X,y = [],[]
            for g in goals:
                dist = distances(nodes,g)
                for p in rng.sample(cells,min(256,len(cells))):
                    X.append(features(p,g))
                    y.append((dist[p]-man(p,g))/100)
            return X,y
        X,y = data(points[4:32])
        V,v = data(points[32:36])
        net = MLPRegressor(hidden_layer_sizes=(16,),random_state=seed,max_iter=120)
        net.fit(X,y)
        model = [net.coefs_[0].T.tolist(), net.intercepts_[0].tolist(),
                 net.coefs_[1].ravel().tolist(),float(net.intercepts_[1][0])]
        rows = []
        for s,g in zip(points[36::2],points[37::2], strict=False):
            row = {}
            for method in ('dijkstra','astar','alt','learned'):
                path,row[method] = search(nodes,s,g,method,landmarks,model)
                assert len(path)-1 == row['dijkstra']['cost'] == row[method]['cost']
            rows.append(row)
        runs.append(dict(seed=seed,points=points,model=model,loss=net.loss_curve_,
                         val_mae_cells=float(100*np.mean(abs(net.predict(V)-v))),pairs=rows))
    save('atlas',meta,runs)


if __name__ == '__main__':
    main()
