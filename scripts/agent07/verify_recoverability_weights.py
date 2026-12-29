"""Independent numerical contract for structural recoverability maps.
Run from a checkout containing the pinned canonical and experimental modules.
Synthetic grid fixtures only; no physical validation.
"""
import math
from fractions import Fraction

from dynnav.planners.grid_map import GridMap
from dynnav.recoverability import RecoverabilityWeights, recoverability_map

from benchmarks.agent10.compact_candidate import compact_map
from benchmarks.agent10.recoverability_candidate import linear_map


def expected(free, cell, safe, weights):
    def adjacent(v, allowed):
        return {u for u in allowed if abs(u[0]-v[0])+abs(u[1]-v[1]) == 1}

    def flood(seed, allowed):
        reached = {seed}
        while True:
            expanded = reached | set().union(*(adjacent(v, allowed) for v in reached))
            if reached == expanded:
                return reached
            reached = expanded

    neighbors = adjacent(cell, free)
    groups = {frozenset(flood(v, free-{cell})) for v in neighbors}
    deficit = Fraction(1, 1+len(groups))
    bottleneck = (Fraction(1), Fraction(1), Fraction(3,4), Fraction(1,4), Fraction(0))[len(neighbors)]
    failure = Fraction(not (flood(cell, free) & safe))
    w = tuple(Fraction(x) for x in weights)
    score = sum(a*b for a,b in zip(w, (deficit,bottleneck,failure), strict=False))/sum(w)
    return len(groups), float(deficit), float(bottleneck), float(failure), float(score)


def verify():
    points = {(x,y) for x in range(3) for y in range(3)}
    ordered = sorted(points)
    weight_sets = [(1.,1.,1.), (1.,2.,3.), (0.,0.,1.), (1e308,1e308,1e308), (1e-308,1e-308,1e-308)]
    invalid = [(float('nan'),1.,1.), (float('inf'),1.,1.), (1.,float('nan'),1.), (1.,1.,float('inf')), (-1.,1.,1.), (0.,0.,0.)]
    all_ok = True
    for fn in (recoverability_map,linear_map,compact_map):
        passed = failed = 0
        examples = []
        for mask in range(1,512):
            free = {v for i,v in enumerate(ordered) if mask & (1<<i)}
            grid = GridMap.from_obstacles(3,3,points-free)
            safe = {(0,0)} if mask%2 else {(2,2)}
            for weights in weight_sets:
                result = fn(grid,safe,RecoverabilityWeights(*weights))
                assert set(result)==free, (fn.__name__, mask, weights)
                for cell,value in result.items():
                    actual = (value.escape_options,value.escape_deficit,value.bottleneck_exposure,value.return_failure,value.irreversibility)
                    want = expected(free,cell,safe,weights)
                    if all(math.isfinite(a) and math.isclose(a,b,abs_tol=1e-14,rel_tol=1e-12) for a,b in zip(actual,want, strict=False)):
                        passed += 1
                    else:
                        failed += 1
                        if len(examples)<2:
                            examples.append((mask,cell,weights,actual,want))
        rejected=0
        for weights in invalid:
            try:
                fn(GridMap(3,1),{(0,0)},RecoverabilityWeights(*weights))
            except ValueError:
                rejected += 1
        print(f'{fn.__name__}: {passed} correct, {failed} incorrect cell/weight cases; {rejected}/{len(invalid)} invalid weights rejected')
        for example in examples:
            print('  example:',example)
        all_ok &= failed==0 and rejected==len(invalid)
    return int(not all_ok)


if __name__ == '__main__':
    raise SystemExit(verify())
