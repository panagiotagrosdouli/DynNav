"""Frozen synthetic endpoint-return benchmark; see protocol v1.1."""
from __future__ import annotations

import argparse
import hashlib
import heapq
import json
import platform
import subprocess
import time
import tracemalloc
from collections import deque
from dataclasses import asdict
from pathlib import Path
from statistics import mean

import numpy as np
import yaml
from dynnav.commitment_hazard import CommitmentClosure, CommitmentHazardModel
from dynnav.experiments.statistics import bootstrap_mean_interval
from dynnav.planners.astar import astar
from dynnav.planners.commitment_aware_astar import CommitmentAwareAStarConfig, commitment_aware_astar
from dynnav.planners.commitment_safe_return_astar import SafeReturnConstraintConfig, commitment_safe_return_astar
from dynnav.planners.grid_map import GridMap
from dynnav.planners.hazard_reliability_astar import (
    HazardReliabilityAStarConfig,
    HazardReliabilityMode,
    hazard_reliability_astar,
)
from dynnav.recoverability_belief import TopologyHazardBelief, exact_safe_return_probability

PROTOCOL = Path("experiments/protocols/correlated_hazard_benchmark_v1_1.yaml")


def neighbors(grid, cell):
    x, y = cell
    for nxt in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
        if 0 <= nxt[0] < grid.width and 0 <= nxt[1] < grid.height and nxt not in grid.obstacles:
            yield nxt


def reachable(grid, cell, safe, blocked):
    if cell in blocked:
        return False
    seen = {cell}
    queue = deque([cell])
    while queue:
        cur = queue.popleft()
        if cur in safe:
            return True
        for nxt in neighbors(grid, cur):
            if nxt not in seen and nxt not in blocked:
                seen.add(nxt)
                queue.append(nxt)
    return False


def active_after(active, a, b, closures):
    for i, closure in enumerate(closures):
        if closure.trigger == (a,b):
            active |= 1 << i
    return active


def active_path(path, closures):
    active = 0
    for a,b in zip(path,path[1:],strict=False):
        active = active_after(active,a,b,closures)
    return active


def closure_mask_cells(closures, mask):
    return {c.closure_cell for i,c in enumerate(closures) if mask & (1 << i)}


def realized_return(grid, cell, safe, closures, active, outcome):
    return reachable(grid, cell, safe, closure_mask_cells(closures,active & outcome))


def probability(grid, cell, safe, closures, active, masses):
    """Independent enumeration, including active current-cell conditioning."""
    numerator = denominator = 0.
    for outcome, mass in enumerate(masses):
        blocked = closure_mask_cells(closures, active & outcome)
        if cell in blocked:
            continue
        denominator += mass
        if reachable(grid,cell,safe,blocked):
            numerator += mass
    if denominator <= 0:
        raise ValueError("impossible current-cell conditioning")
    return numerator/denominator


def reference_search(grid,start,goal,safe,closures,masses,mode,weight,floor):
    """Independent Dijkstra; state-only has no activation state."""
    initial = (start,0)
    queue = [(0.,initial)]
    best = {initial:0.}
    while queue:
        cost,state = heapq.heappop(queue)
        if cost != best[state]:
            continue
        cell,active = state
        if cell == goal:
            return cost
        for nxt in neighbors(grid,cell):
            nxt_active = 0 if mode=="state" else active_after(active,cell,nxt,closures)
            p = probability(grid,nxt,safe,closures,3 if mode=="state" else nxt_active,masses)
            if mode=="hard" and p < floor:
                continue
            new = cost+1+(0 if mode=="hard" else weight*(1-p))
            target = (nxt,nxt_active)
            if new < best.get(target,float("inf")):
                best[target] = new
                heapq.heappush(queue,(new,target))
    return None


def perfect_information(grid,start,goal,safe,closures,outcome):
    """Shortest outbound route with endpoint connectivity in the known realization."""
    initial=(start,0)
    queue=deque([initial])
    parent={initial:None}
    expanded=0
    while queue:
        state=queue.popleft()
        expanded+=1
        cell,active=state
        if cell==goal and realized_return(grid,cell,safe,closures,active,outcome):
            path=[]
            while state is not None:
                path.append(state[0])
                state=parent[state]
            return tuple(reversed(path)),expanded
        for nxt in neighbors(grid,cell):
            target=(nxt,active_after(active,cell,nxt,closures))
            if target not in parent:
                parent[target]=state
                queue.append(target)
    return (),expanded


def measured(call):
    tracemalloc.start()
    start=time.perf_counter_ns()
    try:
        result=call()
        duration=(time.perf_counter_ns()-start)/1e6
        _,peak=tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    return result,duration,peak


def scenario(row):
    grid=GridMap.from_obstacles(row["width"],row["height"],map(tuple,row["obstacles"]))
    start,goal=tuple(row["start"]),tuple(row["goal"])
    safe=set(map(tuple,row["safe_cells"]))
    closures=tuple(CommitmentClosure(tuple(map(tuple,trigger)),tuple(cell),.5)
                   for trigger,cell in zip(row["triggers"],row["closure_cells"],strict=True))
    return grid,start,goal,safe,closures


def joint_model(closures,masses):
    return CommitmentHazardModel(closures,{
        frozenset(closure_mask_cells(closures,i)):mass for i,mass in enumerate(masses)})


def build_plans(row,condition,masses,protocol):
    grid,start,goal,safe,closures=scenario(row)
    weight,floor=protocol["weight"],protocol["hard_floor"]
    independent=[.25]*4
    marginal=TopologyHazardBelief({c.closure_cell:.5 for c in closures})
    product=CommitmentHazardModel(closures)
    joint=joint_model(closures,masses)
    joint.validate(grid)
    soft_cfg=CommitmentAwareAStarConfig(recoverability_weight=weight)
    calls=[
        lambda: astar(grid,start,goal),
        lambda: hazard_reliability_astar(grid,start,goal,safe_cells=safe,hazard=marginal,
                    mode=HazardReliabilityMode.EXACT_RETURN,config=HazardReliabilityAStarConfig(reliability_weight=weight)),
        lambda: commitment_aware_astar(grid,start,goal,safe_cells=safe,hazard_model=product,config=soft_cfg),
        lambda: commitment_aware_astar(grid,start,goal,safe_cells=safe,hazard_model=joint,config=soft_cfg),
        lambda: commitment_safe_return_astar(grid,start,goal,safe_cells=safe,hazard_model=product,
                    config=SafeReturnConstraintConfig(minimum_return_probability=floor)),
    ]
    plans=[]
    for i,call in enumerate(calls):
        result,ms,peak=measured(call)
        path=tuple(result.path)
        active=active_path(path,closures)
        true=probability(grid,goal,safe,closures,active,masses) if result.success else None
        estimate=None
        if result.success:
            if not path or path[0]!=start or path[-1]!=goal or any(b not in neighbors(grid,a) for a,b in zip(path,path[1:],strict=False)):
                raise AssertionError("invalid outbound path")
            if i==1:
                estimate=exact_safe_return_probability(grid,goal,safe,marginal)
            elif i in (2,3,4):
                estimate=result.final_return_probability
            if i in (1,2,3,4):
                law=masses if i==3 else independent
                expected=reference_search(grid,start,goal,safe,closures,law,
                    "state" if i==1 else "hard" if i==4 else "soft",weight,floor)
                actual=result.geometric_length if i==4 else result.cost
                if expected is None or abs(actual-expected)>1e-9:
                    raise AssertionError("independent optimum mismatch")
            if i==4:
                prefix=0
                for a,b in zip(path,path[1:],strict=False):
                    prefix=active_after(prefix,a,b,closures)
                    if probability(grid,b,safe,closures,prefix,independent)<floor:
                        raise AssertionError("hard prefix violates floor")
        expected_steps=(row["expected_shortest_steps"] if i in (0,1) or
                        (i==3 and condition=="negative_dependence") else row["expected_detour_steps"])
        if not result.success or len(path)-1!=expected_steps:
            raise AssertionError(f"frozen known answer differs: {row['id']} {condition} {i} {path}")
        if i==1 and result.cost!=row["expected_state_only_cost"]:
            raise AssertionError("frozen state-only cost differs")
        if i==3 and abs(result.cost-expected_steps)>1e-9:
            raise AssertionError("frozen joint cost differs")
        plans.append({"method":protocol["methods"][i],"path":path,"active_mask":active,
                      "goal_arrival":bool(result.success),"outbound_steps":len(path)-1 if path else None,
                      "true_endpoint_return":true,"estimated_endpoint_return":estimate,
                      "absolute_error":abs(estimate-true) if estimate is not None and true is not None else None,
                      "runtime_ms":ms,"peak_tracemalloc_bytes":peak,"nodes_expanded":result.nodes_expanded})
    for outcome in range(4):
        (path,expanded),ms,peak=measured(lambda:perfect_information(grid,start,goal,safe,closures,outcome))
        expected_steps=row["expected_detour_steps"] if outcome==3 else row["expected_shortest_steps"]
        if not path or len(path)-1!=expected_steps:
            raise AssertionError("frozen perfect-information known answer differs")
        plans.append({"method":protocol["methods"][5],"known_outcome":outcome,"path":path,
                      "active_mask":active_path(path,closures),"goal_arrival":bool(path),
                      "outbound_steps":len(path)-1 if path else None,"true_endpoint_return":None,
                      "estimated_endpoint_return":None,"absolute_error":None,"runtime_ms":ms,
                      "peak_tracemalloc_bytes":peak,"nodes_expanded":expanded})
    return plans


def sample_outcomes(seed,masses,count):
    rng=np.random.Generator(np.random.PCG64(seed))
    cumulative=np.cumsum(masses)
    return np.searchsorted(cumulative,rng.random(count),side="right").tolist()


def batch(row,condition,masses,seed,protocol):
    grid,_,goal,safe,closures=scenario(row)
    plans=build_plans(row,condition,masses,protocol)
    missions=[]
    for index,outcome in enumerate(sample_outcomes(seed,masses,protocol["missions_per_seed_condition_scenario"])):
        ids=[0,1,2,3,4,5+outcome]
        successes=[int(plans[i]["goal_arrival"] and realized_return(grid,goal,safe,closures,plans[i]["active_mask"],outcome)) for i in ids]
        missions.append([index,outcome,ids,successes])
    return {"scenario":row["id"],"condition":condition,"seed":seed,"plans":plans,"missions":missions}


def summary(batches,protocol):
    groups={}
    for b in batches:
        groups.setdefault((b["scenario"],b["condition"]),[]).append(b)
    results=[]
    for (scenario_id,condition),group in groups.items():
        methods=[]
        seed_rates=[]
        seed_errors=[]
        for i,name in enumerate(protocol["methods"]):
            rates=[mean(row[3][i] for row in b["missions"]) for b in group]
            seed_rates.append(rates)
            estimates=[mean(b["plans"][row[2][i]]["absolute_error"] for row in b["missions"])
                       for b in group] if i in (1,2,3,4) else None
            seed_errors.append(estimates)
            all_plans=[p for b in group for p in b["plans"] if p["method"]==name]
            count=sum(len(b["missions"]) for b in group)
            methods.append({"method":name,"missions":count,"successes":sum(row[3][i] for b in group for row in b["missions"]),
                "success_rate":mean(rates),"success_seed_ci":asdict(bootstrap_mean_interval(rates,resamples=protocol["bootstrap_resamples"],seed=protocol["bootstrap_seed"])),
                "goal_arrivals":sum(b["plans"][row[2][i]]["goal_arrival"] for b in group for row in b["missions"]),
                "mean_outbound_steps":mean(b["plans"][row[2][i]]["outbound_steps"] for b in group for row in b["missions"]),
                "mean_absolute_error":mean(estimates) if estimates else None,
                "timed_plan_count":len(all_plans),"mean_runtime_ms":mean(p["runtime_ms"] for p in all_plans),
                "mean_peak_tracemalloc_bytes":mean(p["peak_tracemalloc_bytes"] for p in all_plans),
                "mean_nodes_expanded":mean(p["nodes_expanded"] for p in all_plans)})
        paired=[]
        for base,candidate in [(2,3),(1,3),(0,1),(0,2),(0,3),(0,4)]:
            delta=[a-b for a,b in zip(seed_rates[candidate],seed_rates[base],strict=True)]
            error=None
            if seed_errors[base] is not None and seed_errors[candidate] is not None:
                error=asdict(bootstrap_mean_interval([a-b for a,b in zip(seed_errors[candidate],seed_errors[base],strict=True)],resamples=protocol["bootstrap_resamples"],seed=protocol["bootstrap_seed"]))
            paired.append({"baseline":protocol["methods"][base],"candidate":protocol["methods"][candidate],
                "success_difference_seed_ci":asdict(bootstrap_mean_interval(delta,resamples=protocol["bootstrap_resamples"],seed=protocol["bootstrap_seed"])),
                "absolute_error_difference_seed_ci":error,
                "candidate_only_successes":sum(row[3][candidate]>row[3][base] for b in group for row in b["missions"]),
                "baseline_only_successes":sum(row[3][base]>row[3][candidate] for b in group for row in b["missions"])})
        results.append({"scenario":scenario_id,"condition":condition,"methods":methods,"paired":paired})
    return results


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    protocol=yaml.safe_load(PROTOCOL.read_text())
    batches=[]
    for row in protocol["scenarios"]:
        for condition,masses in protocol["joint_conditions"].items():
            for seed in protocol["master_seeds"]:
                b=batch(row,condition,masses,seed,protocol)
                batches.append(b)
                key=[b["scenario"],b["condition"],b["seed"]]
                print("EVIDENCE_PLAN "+json.dumps([key,b["plans"]],separators=(",",":"),allow_nan=False),flush=True)
                for i in range(0,len(b["missions"]),25):
                    print("EVIDENCE_MISSIONS "+json.dumps([key,b["missions"][i:i+25]],separators=(",",":"),allow_nan=False),flush=True)
    result={"evidence_class":"controlled_synthetic_endpoint_return_monte_carlo",
            "source_commit":subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),
            "protocol":str(PROTOCOL),"protocol_sha256":hashlib.sha256(PROTOCOL.read_bytes()).hexdigest(),
            "environment":{"python":platform.python_version(),"numpy":np.__version__,"platform":platform.platform()},
            "master_seeds":protocol["master_seeds"],"latent_missions":sum(len(b["missions"]) for b in batches),
            "method_evaluations":sum(len(b["missions"])*len(protocol["methods"]) for b in batches),
            "physical_robot_trials":0,"closed_loop_execution":False,
            "mission_columns":["mission_index","latent_outcome","plan_indices_in_method_order","mission_success_in_method_order"],
            "methods":protocol["methods"],"summary":summary(batches,protocol)}
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps({**result,"batches":batches},separators=(",",":"),allow_nan=False)+"\n")
    for group in result["summary"]:
        print("EVIDENCE_SUMMARY "+json.dumps(group,separators=(",",":"),allow_nan=False),flush=True)
    print("EVIDENCE_META "+json.dumps({k:v for k,v in result.items() if k!="summary"},separators=(",",":"),allow_nan=False),flush=True)


if __name__=="__main__":
    main()
