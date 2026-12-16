"""Independent graph oracle and obstructed-map benchmark; no production edits."""
import json
import random
from dataclasses import asdict

from dynnav.planners.grid_map import GridMap
from benchmarks.agent10.recoverability_candidate import linear_map
from benchmarks.agent10.run import benchmark, blob


def components(vertices):
    remaining = set(vertices)
    groups = []
    while remaining:
        group = {remaining.pop()}
        todo = list(group)
        while todo:
            x, y = todo.pop()
            for v in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
                if v in remaining:
                    remaining.remove(v)
                    group.add(v)
                    todo.append(v)
        groups.append(group)
    return groups


def independent_check():
    cells = [(x,y) for x in range(3) for y in range(2)]
    masks = [{v for i,v in enumerate(cells) if mask & (1 << i)} for mask in range(64)]
    count = 0
    for free in masks:
        grid = GridMap.from_obstacles(3,2,set(cells)-free)
        for safe in masks:
            result = linear_map(grid,safe)
            if set(result) != free:
                raise AssertionError('free cells')
            for v, state in result.items():
                x,y = v
                neighbors = free & {(x-1,y),(x+1,y),(x,y-1),(x,y+1)}
                branches = sum(bool(g & neighbors) for g in components(free-{v}))
                reachable = any(v in g and bool(g & safe) for g in components(free))
                if state.escape_options != branches or state.return_failure != float(not reachable):
                    raise AssertionError((free,safe,v,asdict(state)))
            count += 1
    return count


def main():
    rng = random.Random(20261216)
    cases = {
        'random_20x20_35pct': GridMap.from_obstacles(20,20,[(x,y) for x in range(20) for y in range(20) if rng.random()<.35]),
        'partitioned_30x30': GridMap.from_obstacles(30,30,[(x,y) for x in (9,19) for y in range(30)]),
        'isolated_20x20': GridMap.from_obstacles(20,20,[(x,y) for x in range(20) for y in range(20) if (x+y)%2]),
    }
    result = {'candidate_blob':blob('benchmarks/agent10/recoverability_candidate.py'),
              'independent_cases':independent_check(), 'seed':20261216,'warmups':2,'repetitions':12,'cases':{}}
    for name, grid in cases.items():
        safe = {(0,0)}
        result['cases'][name] = {'free_cells':grid.width*grid.height-len(grid.obstacles),'obstacles':len(grid.obstacles),'measurements':benchmark(grid,safe)}
    print(json.dumps(result,indent=2,allow_nan=False))


if __name__ == '__main__':
    main()
