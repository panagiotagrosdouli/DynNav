"""Matched support benchmarks. Run: python -m benchmarks.agent10.support_benchmark."""
import itertools
import json
import os
import platform
import time
import tracemalloc
from functools import partial

from benchmarks.agent10.hazard_benchmark import PAIRS, verify
from benchmarks.agent10.run import blob
from benchmarks.agent10.support_candidate import independent_support, joint_support
from dynnav.planners.grid_map import GridMap
from dynnav.recoverability_belief import TopologyHazardBelief
from dynnav.recoverability_joint import JointTopologyHazardBelief


def measure(pair, candidate, args, batch=1):
    methods = dict(original=pair[0], lazy=partial(pair[1], lazy=True), support=candidate)
    expected = methods['original'](*args)
    results = {name: {'wall_ms': [], 'cpu_ms': []} for name in methods}
    names = list(methods)
    for i in range(-2, 7):
        for name in names[i%3:] + names[:i%3]:
            f = methods[name]
            t, c = time.perf_counter_ns(), time.process_time_ns()
            for _ in range(batch):
                value = f(*args)
                if value != expected:
                    raise AssertionError((name, value, expected))
            cpu, wall = (time.process_time_ns()-c)/1e6/batch, (time.perf_counter_ns()-t)/1e6/batch
            if i >= 0:
                results[name]['wall_ms'].append(wall)
                results[name]['cpu_ms'].append(cpu)
    for name, f in methods.items():
        tracemalloc.start()
        value = f(*args)
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        if value != expected:
            raise AssertionError(name)
        results[name]['peak_traced_bytes'] = peak
    return dict(value=expected, batch=batch, methods=results)


def main():
    paths = ['dynnav/planners/grid_map.py', 'dynnav/recoverability_belief.py', 'dynnav/recoverability_joint.py', 'benchmarks/agent10/hazard_candidate.py', 'benchmarks/agent10/hazard_benchmark.py', 'benchmarks/agent10/support_candidate.py', 'benchmarks/agent10/support_benchmark.py', 'benchmarks/agent10/run.py']
    pairs = ((PAIRS[0][0], independent_support), (PAIRS[1][0], joint_support))
    out = dict(source_blobs={p: blob(p) for p in paths}, environment=dict(platform=platform.platform(), python=platform.python_version(), compiler=platform.python_compiler(), affinity=sorted(os.sched_getaffinity(0)) if hasattr(os,'sched_getaffinity') else None), checks=verify(pairs), warmups=2, repetitions=7, cases={})
    out['cases']['zero'] = measure(PAIRS[0], independent_support, (GridMap(64,64), (0,0), {(0,1)}, TopologyHazardBelief({})), batch=100)
    for h, uncertain in ((12,2),(12,12)):
        grid = GridMap(h+2,1)
        cells = [(x,0) for x in range(1,h+1)]
        hazard = TopologyHazardBelief({v:.25 if i<uncertain else 0. for i,v in enumerate(cells)})
        out['cases'][f'independent_h{h}_u{uncertain}'] = measure(PAIRS[0], independent_support, (grid,(0,0),{(h+1,0)},hazard))
    for h in (8,10,12):
        grid = GridMap(h+2,1)
        cells = [(x,0) for x in range(h)]  # includes observed-open start
        support = [frozenset(v for v,b in zip(cells,flags) if b) for flags in itertools.product((False,True),repeat=h)]
        hazard = JointTopologyHazardBelief(frozenset(cells), {s:(3 if len(s)%2 else 1)/(2**(h+1)) for s in support})
        out['cases'][f'joint_h{h}'] = measure(PAIRS[1], joint_support, (grid,(0,0),{(h+1,0)},hazard))
    print(json.dumps(out, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
