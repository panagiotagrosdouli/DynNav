"""Reproduce compact candidate checks and measurements from repository root."""
import itertools
import json
import os
import platform
import random
import time
import tracemalloc

from benchmarks.agent10.compact_candidate import compact_map
from benchmarks.agent10.recoverability_candidate import linear_map
from benchmarks.agent10.run import blob, summary
from dynnav.planners.grid_map import GridMap
from dynnav.recoverability import RecoverabilityWeights, recoverability_map


def verify():
    cells = list(itertools.product(range(3), repeat=2))
    count = 0
    for mask in range(512):
        grid = GridMap.from_obstacles(3, 3, [v for i, v in enumerate(cells) if mask & (1 << i)])
        for safe in [set(), {(-1, -1)}, set(cells)] + [{v} for v in cells]:
            expected = recoverability_map(grid, safe)
            actual = compact_map(grid, safe)
            if actual != expected or list(actual) != list(expected):
                raise AssertionError((mask, safe))
            count += 1
    rng = random.Random(20261216)
    for _ in range(100):
        grid = GridMap.from_obstacles(8, 8, [(x, y) for x in range(8) for y in range(8) if rng.random() < .3])
        safe = {(0, 0), (7, 7)}
        weights = RecoverabilityWeights(2, .5, 3)
        if compact_map(grid, safe, weights) != recoverability_map(grid, safe, weights):
            raise AssertionError(grid)
        count += 1
    return count


def measure(grid):
    safe = {(0, 0)}
    expected = recoverability_map(grid, safe)
    methods = (linear_map, compact_map)
    records = {f.__name__: {'wall': [], 'cpu': []} for f in methods}
    for i in range(-2, 12):
        for f in methods[::(-1 if i % 2 else 1)]:
            start, cpu = time.perf_counter_ns(), time.process_time_ns()
            actual = f(grid, safe)
            elapsed_cpu, elapsed = (time.process_time_ns()-cpu)/1e6, (time.perf_counter_ns()-start)/1e6
            if actual != expected or list(actual) != list(expected):
                raise AssertionError(f.__name__)
            if i >= 0:
                records[f.__name__]['wall'].append(elapsed)
                records[f.__name__]['cpu'].append(elapsed_cpu)
    for f in methods:
        tracemalloc.start()
        actual = f(grid, safe)
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        if actual != expected:
            raise AssertionError(f.__name__)
        r = records[f.__name__]
        r.update(wall=summary(r['wall']), cpu=summary(r['cpu']), peak_traced_bytes=peak)
    return records


def main():
    rng = random.Random(20261216)
    grids = {
        'open20': GridMap(20, 20),
        'random20': GridMap.from_obstacles(20, 20, [(x,y) for x in range(20) for y in range(20) if rng.random() < .35]),
        'partition30': GridMap.from_obstacles(30, 30, [(x,y) for x in (9,19) for y in range(30)]),
        'isolated20': GridMap.from_obstacles(20, 20, [(x,y) for x in range(20) for y in range(20) if (x+y)%2]),
    }
    paths = ['dynnav/recoverability.py', 'dynnav/planners/grid_map.py', 'benchmarks/agent10/recoverability_candidate.py', 'benchmarks/agent10/compact_candidate.py', 'benchmarks/agent10/compact_benchmark.py']
    output = dict(source_blobs={p: blob(p) for p in paths}, environment=dict(python=platform.python_version(), platform=platform.platform(), compiler=platform.python_compiler(), affinity=sorted(os.sched_getaffinity(0))), checks=verify(), warmups=2, repetitions=12, seed=20261216, cases={})
    for name, grid in grids.items():
        output['cases'][name] = dict(free_cells=grid.width*grid.height-len(grid.obstacles), measurements=measure(grid))
    print(json.dumps(output, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
