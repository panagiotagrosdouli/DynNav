"""Bounded synthetic critical-cut accuracy and exact-estimator crossover study."""
import json
import math
import platform
import random
import time
import tracemalloc

from benchmarks.agent10.hazard_candidate import exact_independent_candidate
from benchmarks.agent10.run import blob, summary
from dynnav.planners.grid_map import GridMap
from dynnav.recoverability_belief import TopologyHazardBelief, exact_safe_return_probability
from dynnav.recoverability_cut import critical_return_cut_upper_bound


def evaluate(grid, start, safe, hazard):
    exact = exact_safe_return_probability(grid, start, safe, hazard)
    cut = critical_return_cut_upper_bound(grid, start, safe, hazard).probability_upper_bound
    if cut + 1e-12 < exact:
        raise AssertionError((grid, start, safe, hazard, exact, cut))
    return {'exact': exact, 'upper': cut, 'gap': cut - exact}


def accuracy():
    cases = []
    for p in (0., .1, .5, .9, .99, 1.):
        for name, grid, start, safe, cells, analytic in (
            ('series', GridMap(4,1), (0,0), {(3,0)}, [(1,0),(2,0)], (1-p)**2),
            ('parallel', GridMap.from_obstacles(3,3,[(1,1)]), (0,1), {(2,1)}, [(1,0),(1,2)], 1-p*p),
        ):
            row = evaluate(grid,start,safe,TopologyHazardBelief(dict.fromkeys(cells,p)))
            if not math.isclose(row['exact'],analytic,abs_tol=1e-12,rel_tol=0):
                raise AssertionError(row)
            cases.append(dict(topology=name,p=p,**row))
    rng = random.Random(20261216)
    random_rows = []
    for _ in range(120):
        grid = GridMap.from_obstacles(5,5,[(x,y) for x in range(5) for y in range(5) if (x,y) not in ((0,0),(4,4)) and rng.random()<.2])
        free = [(x,y) for x in range(5) for y in range(5) if grid.passable((x,y))]
        cells = rng.sample(free,min(6,len(free)))
        hazard = TopologyHazardBelief({v:rng.choice((0.,.2,.5,.9,1.)) for v in cells})
        random_rows.append(evaluate(grid,(0,0),{(4,4)},hazard))
    return {'analytic':cases,'random':random_rows}


def crossover(n,h):
    grid = GridMap(n,n)
    start = (0,0)
    safe = {(0,1)}
    hazard = TopologyHazardBelief({(i+2,n-1):.25 for i in range(h)})
    methods = (exact_safe_return_probability,exact_independent_candidate)
    records = {f.__name__: [] for f in methods}
    for i in range(-2,7):
        for f in methods[::(-1 if i%2 else 1)]:
            t = time.perf_counter_ns()
            result = f(grid,start,safe,hazard)
            elapsed = (time.perf_counter_ns()-t)/1e6
            if result != 1.0:
                raise AssertionError(result)
            if i>=0:
                records[f.__name__].append(elapsed)
    out = {}
    for f in methods:
        tracemalloc.start()
        result = f(grid,start,safe,hazard)
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        if result != 1.0:
            raise AssertionError(result)
        out[f.__name__] = dict(wall=summary(records[f.__name__]),peak_traced_bytes=peak)
    return out


def main():
    paths = ['dynnav/planners/grid_map.py','dynnav/recoverability_belief.py','dynnav/recoverability_cut.py','benchmarks/agent10/hazard_candidate.py','benchmarks/agent10/run.py','benchmarks/agent10/cut_crossover.py']
    print(json.dumps({'source_blobs':{p:blob(p) for p in paths},'environment':platform.platform(),'python':platform.python_version(),'seed':20261216,'warmups':2,'repetitions':7,'accuracy':accuracy(),'crossover':{f'{n}x{n}_h{h}':crossover(n,h) for n,h in ((64,0),(64,1),(128,4))}},indent=2,allow_nan=False))


if __name__ == '__main__':
    main()
