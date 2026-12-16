"""Run from repo root: python -m benchmarks.agent10.run > agent10-results.json."""
import cProfile
import hashlib
import json
import os
import platform
import pstats
import random
import statistics
import subprocess
import time
import tracemalloc
from pathlib import Path

from dynnav.planners.grid_map import GridMap
from dynnav.recoverability import RecoverabilityWeights, recoverability_map
from benchmarks.agent10.recoverability_candidate import linear_map


def blob(path):
    data = Path(path).read_bytes()
    return hashlib.sha1(f'blob {len(data)}\0'.encode() + data).hexdigest()


def compare(grid, safe, weights=None):
    expected = recoverability_map(grid, safe, weights)
    actual = linear_map(grid, safe, weights)
    if expected != actual or list(expected) != list(actual):
        raise AssertionError((grid, safe, weights))
    return expected


def verify():
    cells = [(x, y) for x in range(3) for y in range(3)]
    count = 0
    for mask in range(1 << len(cells)):
        grid = GridMap.from_obstacles(3, 3, [v for i, v in enumerate(cells) if mask & (1 << i)])
        for safe in [set(), {(-1, -1)}, set(cells)] + [{v} for v in cells]:
            compare(grid, safe)
            count += 1
    rng = random.Random(20261216)
    for _ in range(100):
        grid = GridMap.from_obstacles(8, 8, [(x, y) for x in range(8) for y in range(8) if rng.random() < 0.3])
        compare(grid, {(0, 0), (7, 7)}, RecoverabilityWeights(2, 0.5, 3))
        count += 1
    corridor = linear_map(GridMap(1, 2000), {(0, 0)})
    if corridor[(0, 1000)].escape_options != 2 or corridor[(0, 1999)].escape_options != 1:
        raise AssertionError('long corridor')
    return count


def summary(xs):
    ordered = sorted(xs)
    def percentile(q):
        i = q * (len(xs) - 1)
        k = int(i)
        return ordered[k] + (i-k) * (ordered[min(k+1,len(xs)-1)]-ordered[k])
    return dict(p50=statistics.median(xs), p95=percentile(.95), p99=percentile(.99),
                minimum=min(xs), maximum=max(xs), samples=xs)


def benchmark(grid, safe):
    expected = compare(grid, safe)
    methods = [recoverability_map, linear_map]
    records = {f.__name__: {'wall': [], 'cpu': []} for f in methods}
    for i in range(-2, 12):
        for f in methods[::(-1 if i % 2 else 1)]:
            t, c = time.perf_counter_ns(), time.process_time_ns()
            result = f(grid, safe)
            cpu, wall = (time.process_time_ns()-c)/1e6, (time.perf_counter_ns()-t)/1e6
            if result != expected:
                raise AssertionError(f.__name__)
            if i >= 0:
                records[f.__name__]['wall'].append(wall)
                records[f.__name__]['cpu'].append(cpu)
    for f in methods:
        tracemalloc.start()
        result = f(grid, safe)
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        if result != expected:
            raise AssertionError(f.__name__)
        r = records[f.__name__]
        r.update(wall=summary(r['wall']), cpu=summary(r['cpu']), peak_traced_bytes=peak)
    return records


def main():
    profile = cProfile.Profile()
    profile.runcall(recoverability_map, GridMap(20, 20), {(0, 0)})
    stats = pstats.Stats(profile)
    top = sorted(stats.stats.items(), key=lambda item: item[1][3], reverse=True)[:12]
    try:
        commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True, stderr=subprocess.DEVNULL).strip()
    except subprocess.CalledProcessError:
        commit = None
    result = dict(commit=commit, source_blobs={p: blob(p) for p in
        ['dynnav/recoverability.py', 'dynnav/planners/grid_map.py']},
        environment=dict(python=platform.python_version(), platform=platform.platform(),
                         compiler=platform.python_compiler(), affinity=sorted(os.sched_getaffinity(0)) if hasattr(os,'sched_getaffinity') else None),
        warmups=2, repetitions=12, oracle_cases=verify(),
        profile=[dict(function=k[2], calls=v[1], cumulative_seconds=v[3]) for k,v in top],
        cases={str(n): benchmark(GridMap(n,n), {(0,0)}) for n in (10,20)})
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
