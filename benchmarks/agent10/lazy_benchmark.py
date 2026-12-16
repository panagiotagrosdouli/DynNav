"""Matched query-local lazy adjacency regression study."""
import itertools
import json
import platform
import time
import tracemalloc
from functools import partial

from benchmarks.agent10.hazard_benchmark import PAIRS, verify
from benchmarks.agent10.run import blob, summary
from dynnav.planners.grid_map import GridMap
from dynnav.recoverability_belief import TopologyHazardBelief
from dynnav.recoverability_joint import JointTopologyHazardBelief


def measure(pair,args):
    methods = dict(original=pair[0], eager=pair[1], lazy=partial(pair[1],lazy=True))
    expected = methods['original'](*args)
    results = {name: {'wall':[], 'cpu':[]} for name in methods}
    names = list(methods)
    for i in range(-2,9):
        order = names[i%3:] + names[:i%3]
        for name in order:
            t,c = time.perf_counter_ns(),time.process_time_ns()
            value = methods[name](*args)
            cpu,wall = (time.process_time_ns()-c)/1e6,(time.perf_counter_ns()-t)/1e6
            if value != expected:
                raise AssertionError((name,value,expected))
            if i>=0:
                results[name]['wall'].append(wall)
                results[name]['cpu'].append(cpu)
    for name,f in methods.items():
        tracemalloc.start()
        value = f(*args)
        _,peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        if value != expected:
            raise AssertionError(name)
        row = results[name]
        row.update(wall=summary(row['wall']),cpu=summary(row['cpu']),peak_traced_bytes=peak)
    return dict(value=expected,methods=results)


def main():
    pairs = tuple((ref,partial(candidate,lazy=True)) for ref,candidate in PAIRS)
    paths = ['dynnav/planners/grid_map.py','dynnav/recoverability_belief.py','dynnav/recoverability_joint.py','benchmarks/agent10/hazard_candidate.py','benchmarks/agent10/hazard_benchmark.py','benchmarks/agent10/lazy_benchmark.py','benchmarks/agent10/run.py']
    out = dict(source_blobs={p:blob(p) for p in paths},environment=platform.platform(),python=platform.python_version(),checks_lazy=verify(pairs),checks_eager=verify(),warmups=2,repetitions=9,cases={})
    for n,h in ((64,0),(64,1),(128,4)):
        grid = GridMap(n,n)
        hazard = TopologyHazardBelief({(i+2,n-1):.25 for i in range(h)})
        out['cases'][f'near_{n}_h{h}'] = measure(PAIRS[0],(grid,(0,0),{(0,1)},hazard))
    grid = GridMap.from_obstacles(12,3,[(x,1) for x in range(1,11)])
    cells = [(x,y) for y in (0,2) for x in range(1,6)]
    independent = TopologyHazardBelief(dict.fromkeys(cells,.25))
    support = [frozenset(v for v,b in zip(cells,flags) if b) for flags in itertools.product((False,True),repeat=len(cells))]
    joint = JointTopologyHazardBelief(frozenset(cells),{s:(3 if len(s)%2 else 1)/2048 for s in support})
    for name,pair,hazard in zip(('independent','joint'),PAIRS,(independent,joint)):
        out['cases'][f'far_{name}_h10'] = measure(pair,(grid,(0,1),{(11,1)},hazard))
    print(json.dumps(out,indent=2,allow_nan=False))


if __name__ == '__main__':
    main()
