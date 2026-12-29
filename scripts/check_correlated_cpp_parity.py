"""Execute C++ search driver and compare against canonical Python planners."""
from __future__ import annotations

import argparse
import json
import math
import subprocess
from collections import Counter
from pathlib import Path

from dynnav.commitment_hazard import CommitmentClosure, CommitmentHazardModel
from dynnav.planners.commitment_aware_astar import (
    CommitmentAwareAStarConfig,
    commitment_aware_astar,
)
from dynnav.planners.commitment_safe_return_astar import (
    SafeReturnConstraintConfig,
    commitment_safe_return_astar,
)
from dynnav.planners.grid_map import GridMap
from dynnav.recoverability_belief import TopologyHazardBelief, exact_safe_return_probability
from dynnav.recoverability_joint import exact_joint_safe_return_probability


def problem(width, law):
    grid=GridMap.from_obstacles(width,3,[(x,1) for x in range(1,width-1)])
    safe={(0,0)} if width==5 else {(0,0),(0,2)}
    top,bottom=(2,0),(2,2)
    closures=(CommitmentClosure(((1,0),top),top,.5),
              CommitmentClosure((top,(3,0)),bottom,.5))
    distributions=[None,{frozenset():.25,frozenset({top}):.25,frozenset({bottom}):.25,frozenset({top,bottom}):.25},
                   {frozenset():.5,frozenset({top,bottom}):.5},
                   {frozenset({top}):.5,frozenset({bottom}):.5}]
    return grid,safe,closures,CommitmentHazardModel(closures,distributions[law])


def active_indices(mask):
    return frozenset(i for i in range(2) if mask & (1<<i))


def probability(grid,cell,safe,model,active):
    if model.joint_realization_probability is not None:
        return exact_joint_safe_return_probability(grid,cell,safe,model.joint_belief_for_active_closures(active))
    return exact_safe_return_probability(grid,cell,safe,TopologyHazardBelief({
        model.closures[i].closure_cell:model.closures[i].closure_probability for i in active}))


def compare(executable):
    output=subprocess.check_output([str(executable.resolve())],text=True)
    records=[]
    seen=set()
    counts=Counter()
    for line in output.splitlines():
        fields=line.split()
        kind,width,law=fields[0],int(fields[1]),int(fields[2])
        grid,safe,closures,model=problem(width,law)
        def cell(i):
            return i % width, i // width
        if kind=="P":
            mask,index=int(fields[3]),int(fields[4])
            expected=probability(grid,cell(index),safe,model,active_indices(mask))
            actual=float(fields[5])
            assert math.isclose(actual,expected,rel_tol=0,abs_tol=1e-12),line
            key=(kind,width,law,mask,index)
            records.append({"kind":"oracle","width":width,"law":law,"active_mask":mask,
                            "cell":index,"cpp":actual,"python":expected})
        elif kind=="R":
            floor,start,mask=float(fields[3]),int(fields[4]),int(fields[5])
            success=bool(int(fields[6]))
            cost,minimum,final=map(float,fields[7:10])
            final_mask,length=int(fields[10]),int(fields[11])
            path=tuple(cell(int(x)) for x in fields[12:])
            assert length==len(path),line
            initial=active_indices(mask)
            goal=(width-1,1)
            if floor<0:
                py=commitment_aware_astar(grid,cell(start),goal,safe_cells=safe,hazard_model=model,
                        initial_activated_closures=initial,config=CommitmentAwareAStarConfig(recoverability_weight=8.))
                expected_cost=py.cost
            else:
                py=commitment_safe_return_astar(grid,cell(start),goal,safe_cells=safe,hazard_model=model,
                        initial_activated_closures=initial,config=SafeReturnConstraintConfig(minimum_return_probability=floor))
                expected_cost=py.geometric_length
            assert success==py.success,line
            if success:
                assert path[0]==cell(start) and path[-1]==goal,line
                active=initial
                profile=[probability(grid,path[0],safe,model,active)]
                for a,b in zip(path,path[1:],strict=False):
                    assert b in grid.neighbors4(a),line
                    active |= frozenset(i for i,c in enumerate(closures) if c.trigger==(a,b))
                    profile.append(probability(grid,b,safe,model,active))
                assert final_mask==sum(1<<i for i in active),line
                assert math.isclose(minimum,min(profile),rel_tol=0,abs_tol=1e-12),line
                assert math.isclose(final,profile[-1],rel_tol=0,abs_tol=1e-12),line
                assert math.isclose(cost,expected_cost,rel_tol=0,abs_tol=1e-12),line
                assert math.isclose(cost,len(path)-1+(8.*sum(1-p for p in profile[1:]) if floor<0 else 0),rel_tol=0,abs_tol=1e-12),line
                if floor>=0:
                    assert min(profile)>=floor,line
            else:
                assert not path,line
            key=(kind,width,law,floor,start,mask)
            records.append({"kind":"search","width":width,"law":law,"floor":floor,"start":start,
                            "initial_mask":mask,"success":success,"cpp_cost":cost if success else None,
                            "python_cost":expected_cost if success else None,
                            "cpp_path":path,"python_path":py.path,
                            "cpp_minimum":minimum if success else None,"cpp_final":final if success else None})
        else:
            raise ValueError(f"Unknown record: {line}")
        assert key not in seen,key
        seen.add(key)
        counts[kind]+=1
    assert counts=={"P":416,"R":576},counts
    return {"evidence_class":"synthetic_cpp_python_fixed_model_parity",
            "oracle_comparisons":counts["P"],"search_comparisons":counts["R"],
            "successful_searches":sum(r["kind"]=="search" and r["success"] for r in records),
            "infeasible_searches":sum(r["kind"]=="search" and not r["success"] for r in records),
            "law_codes":{"0":"independent","1":"explicit_product","2":"positive","3":"negative"},
            "path_equality_required":False,"physical_robot_trials":0,"live_nav2_request_tested":False,
            "records":records}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable",type=Path)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    report=compare(args.executable)
    report["source_commit"]=subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    for record in report["records"]:
        print("PARITY_ROW "+json.dumps(record,separators=(",",":"),allow_nan=False))
    print("PARITY_META "+json.dumps({k:v for k,v in report.items() if k!="records"},sort_keys=True))


if __name__=="__main__":
    main()
