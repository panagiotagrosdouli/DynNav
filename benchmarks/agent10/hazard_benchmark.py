"""Reproduce via python -m benchmarks.agent10.hazard_benchmark."""
import cProfile
import itertools
import json
import os
import platform
import pstats
import random
import time
import tracemalloc

from dynnav.planners.grid_map import GridMap
from dynnav.recoverability_belief import TopologyHazardBelief, exact_safe_return_probability
from dynnav.recoverability_joint import JointTopologyHazardBelief, exact_joint_safe_return_probability
from benchmarks.agent10.hazard_candidate import exact_independent_candidate, exact_joint_candidate
from benchmarks.agent10.run import blob, summary


PAIRS = ((exact_safe_return_probability, exact_independent_candidate),
         (exact_joint_safe_return_probability, exact_joint_candidate))


def check(pair, args, **kwargs):
    outcomes = []
    for f in pair:
        try:
            outcomes.append(('value', f(*args, **kwargs)))
        except ValueError as exc:
            outcomes.append(('ValueError', str(exc)))
    if outcomes[0] != outcomes[1]:
        raise AssertionError((args, kwargs, outcomes))
    return outcomes[0]


def verify(pairs=PAIRS):
    rng = random.Random(20261216)
    count = 0
    for _ in range(250):
        grid = GridMap.from_obstacles(4, 3, [(x,y) for x in range(4) for y in range(3) if rng.random()<.25])
        free = [(x,y) for x in range(4) for y in range(3) if grid.passable((x,y))]
        cells = rng.sample(free, min(5,len(free)))
        start = rng.choice([(x,y) for x in range(-1,5) for y in range(3)])
        safe = set(rng.sample([(x,y) for x in range(-1,5) for y in range(3)],rng.randrange(4)))
        independent = TopologyHazardBelief({v:rng.choice([0.,.125,.5,.75,1.]) for v in cells})
        supports = [frozenset(v for v,b in zip(cells,flags) if b) for flags in itertools.product((False,True),repeat=len(cells))]
        weights = [rng.randrange(5) for _ in supports]
        if not sum(weights):
            weights[0] = 1
        joint = JointTopologyHazardBelief(frozenset(cells),{s:w/sum(weights) for s,w in zip(supports,weights)})
        for pair,hazard in zip(pairs,(independent,joint)):
            check(pair,(grid,start,safe,hazard))
            check(pair,(grid,start,safe,hazard),max_hazard_cells=0)
            count += 2
    grid = GridMap(3,1)
    start, safe = (0,0), {(2,0)}
    for p in (0.,.25,.5,1.):
        hazard = TopologyHazardBelief({(0,0):1.,(1,0):p})
        if check(pairs[0],(grid,start,safe,hazard)) != ('value',1-p):
            raise AssertionError('series analytic')
        count += 1
    joint = JointTopologyHazardBelief(frozenset({start,(1,0)}),{frozenset():.25,frozenset({start,(1,0)}):.75})
    if check(pairs[1],(grid,start,safe,joint)) != ('value',1.):
        raise AssertionError('conditional analytic')
    count += 1
    impossible = JointTopologyHazardBelief(frozenset({start}),{frozenset({start}):1.})
    if check(pairs[1],(grid,start,safe,impossible))[0] != 'ValueError':
        raise AssertionError('impossible observation')
    return count+1


def bench(pair,args):
    expected = check(pair,args)
    records = {f.__name__:{'wall':[],'cpu':[]} for f in pair}
    for i in range(-2,12):
        for f in pair[::(-1 if i%2 else 1)]:
            t,c = time.perf_counter_ns(),time.process_time_ns()
            value = f(*args)
            cpu,wall = (time.process_time_ns()-c)/1e6,(time.perf_counter_ns()-t)/1e6
            if ('value',value) != expected:
                raise AssertionError('value drift')
            if i>=0:
                records[f.__name__]['wall'].append(wall)
                records[f.__name__]['cpu'].append(cpu)
    for f in pair:
        tracemalloc.start()
        value=f(*args)
        _,peak=tracemalloc.get_traced_memory()
        tracemalloc.stop()
        if ('value',value)!=expected:
            raise AssertionError('value drift')
        r=records[f.__name__]
        r.update(wall=summary(r['wall']),cpu=summary(r['cpu']),peak_traced_bytes=peak)
    pr=cProfile.Profile()
    pr.runcall(pair[0],*args)
    stats=pstats.Stats(pr)
    top=sorted(stats.stats.items(),key=lambda item:item[1][3],reverse=True)[:8]
    return {'value':expected[1],'measurements':records,'profile':[{'function':k[2],'calls':v[1],'cumulative_seconds':v[3]} for k,v in top]}


def main():
    source_paths=['dynnav/planners/grid_map.py','dynnav/recoverability_belief.py','dynnav/recoverability_joint.py','benchmarks/agent10/hazard_candidate.py','benchmarks/agent10/hazard_benchmark.py']
    output={'source_blobs':{p:blob(p) for p in source_paths},'environment':{'python':platform.python_version(),'platform':platform.platform(),'compiler':platform.python_compiler(),'affinity':sorted(os.sched_getaffinity(0)) if hasattr(os,'sched_getaffinity') else None},'checks':verify(),'seed':20261216,'warmups':2,'repetitions':12,'cases':{}}
    for layered in (False,True):
        # Two parallel corridors joined at ends; both hazard gates must close to disconnect.
        obstacles={(x,1) for x in range(1,11)}
        layer={(x,y):.2 for x in range(12) for y in range(3)} if layered else {}
        grid=GridMap.from_obstacles(12,3,obstacles,layer,layer)
        cells=[(x,y) for y in (0,2) for x in range(1,6)]
        ind=TopologyHazardBelief(dict.fromkeys(cells,.25))
        # Deliberately dependent distribution: parity-weighted closure cardinality.
        support=[frozenset(v for v,b in zip(cells,flags) if b) for flags in itertools.product((False,True),repeat=len(cells))]
        joint=JointTopologyHazardBelief(frozenset(cells),{s:(3 if len(s)%2 else 1)/2048 for s in support})
        for name,pair,hazard in zip(('independent','joint'),PAIRS,(ind,joint)):
            output['cases'][f'{name}_{"layers" if layered else "plain"}']=bench(pair,(grid,(0,1),{(11,1)},hazard))
    print(json.dumps(output,indent=2,allow_nan=False))


if __name__=='__main__':
    main()
