"""Batched tie scores on a fixed mission map. No ROS or training dependencies."""
import hashlib
import heapq
import json
from pathlib import Path

import numpy as np


def plan(ergo, grid, start, goal):
    checkpoint = Path(__file__).resolve().parents[2]/'experiments/recorded_pilots/atlas.json'
    data = checkpoint.read_bytes()
    run = next(r for r in json.loads(data)['runs'] if r['seed'] == 11)
    weights, bias, output, intercept = run['model']
    cells = [(int(x),int(y)) for y,x in np.argwhere(grid == 0)]
    # Training used row, column. The mission grid uses x, y.
    features = np.array([[y,x,goal[1],goal[0],ergo.manhattan((x,y),goal)]
                         for x,y in cells], dtype=float)
    hidden = np.maximum(0,(features/200) @ np.asarray(weights).T + bias)
    scores = features[:,4] + 100*(hidden @ output + intercept)
    if not np.isfinite(scores).all():
        raise ValueError('invalid neural estimates')
    table = dict(zip(cells, -scores, strict=False))
    result = ergo.search(grid,start,goal,lambda p,g,m: table[p],budget=len(cells)*4)
    frontier = [(0,start)]
    seen = set()
    while frontier:
        cost,p = heapq.heappop(frontier)
        if p in seen:
            continue
        seen.add(p)
        if p == goal:
            break
        x,y = p
        for q in [(x+1,y),(x-1,y),(x,y+1),(x,y-1)]:
            if q in table and q not in seen:
                heapq.heappush(frontier,(cost+1,q))
    if goal not in seen or not result.path or len(result.path)-1 != cost or not result.neural_calls:
        raise RuntimeError('Atlas failed inference or Dijkstra parity')
    return dict(path=result.path, details=dict(method='ERGO with LILocBench MLP tie scores',
                checkpoint_sha256=hashlib.sha256(data).hexdigest(), seed=run['seed'],
                dijkstra_cost=cost, expansions=result.expansions, inference_batches=1,
                neural_cells=len(table), score_lookups=result.neural_calls))
