"""C03 native additive belief-risk planning, scored on later real LiDAR evidence."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import distance_transform_edt, label

ROOT=Path(__file__).resolve().parents[3]
for p in (ROOT,ROOT/"experiments/c00_recorded_history"):
    sys.path.insert(0,str(p))
from dynnav.mapping.occupancy_grid import OccupancyGridMetadata
from eval_real_map_proximity_risk import sample_connected_pairs, search, validate_path

from experiments.c00_recorded_history.evaluate import acquire, read_poses, reconstruct_windows
from experiments.c00_recorded_history.history_core import examples
from experiments.recorded_observation_bounds import observed_cells, paired_fraction_bounds

SEED=20261215
WEIGHT=8.
QUERIES=8
MIN_SCANS=4
MIN_DISTANCE=5
CROSS=np.array([[0,1,0],[1,1,1],[0,1,0]])


def fit_history(rows):
    if rows.ndim!=2 or rows.shape[1]!=4 or len(rows)<100 or not np.isin(rows[:,2:],(0,1)).all():
        raise ValueError("insufficient valid training observations")
    if len(np.unique(rows[:,2]))!=2 or len(np.unique(rows[:,3]))!=2:
        raise ValueError("both history and outcome classes required")
    h,y=rows[:,2],rows[:,3]
    prior=float((y.sum()+1)/(len(y)+2))
    counts=np.bincount(h,minlength=2)
    positives=np.bincount(h,weights=y,minlength=2)
    rates=(positives+10*prior)/(counts+10)
    return dict(global_probability=prior,history_probability=rates.tolist(),
                training_count=len(rows),history_counts=counts.tolist(),
                history_positives=positives.tolist())


def plan_window(current,previous,model,seed):
    """No future array or labels enter endpoint selection, risk or planning."""
    if current.shape!=previous.shape or not all(np.isin(a,(-1,0,1)).all() for a in (current,previous)):
        raise ValueError("invalid observed maps")
    free=current==0
    grid=(~free).astype(np.uint8)
    components,n=label(free,structure=CROSS)
    if n==0:
        return [],"no observed-free component"
    counts=np.bincount(components.ravel())
    counts[0]=0
    if counts.max()<2:
        return [],"no connected pair"
    try:
        pairs=sample_connected_pairs(grid,QUERIES,seed,MIN_DISTANCE)
    except ValueError as exc:
        return [],str(exc)
    # Use actual prior observations, not the later labels. Unknown history
    # falls back to training prevalence. All methods use the identical mask.
    p=np.full(current.shape,model["global_probability"],dtype=float)
    for h in (0,1):
        p[previous==h]=model["history_probability"][h]
    # Explicit geometric comparator, not a physical collision probability.
    d=distance_transform_edt(np.pad(free,1,constant_values=False))[1:-1,1:-1]
    proximity=np.exp(-d/5.)
    rows=[]
    for i,(start,goal) in enumerate(pairs):
        methods={}
        for name,risk,weight in (("shortest",p,0.),("proximity",proximity,WEIGHT),
                                 ("recorded_history",p,WEIGHT)):
            path,expansions,cost=search(grid,start,goal,risk,weight)
            if not validate_path(grid,path,start,goal):
                raise AssertionError("invalid native C03 planned route")
            expected=len(path)-1+weight*sum(float(risk[y,x]) for x,y in path[1:])
            if not np.isclose(cost,expected,rtol=0,atol=1e-7):
                raise AssertionError("additive objective mismatch")
            methods[name]=dict(path=[list(v) for v in path],steps=len(path)-1,
                expansions=expansions,objective=cost,
                predicted_history_risk_sum=sum(float(p[y,x]) for x,y in path[1:]))
        baseline=methods["shortest"]
        learned=methods["recorded_history"]
        if learned["objective"]>baseline["steps"]+WEIGHT*baseline["predicted_history_risk_sum"]+1e-7:
            raise AssertionError("weighted optimum worse than shortest candidate")
        rows.append(dict(query=i,start=list(start),goal=list(goal),methods=methods))
    return rows,None


def score_path(path,later):
    cells=observed_cells(path,later)
    values=np.asarray([later[y,x] for x,y in cells],dtype=int)
    if not len(values) or not np.isin(values,(-1,0,1)).all():
        raise ValueError("invalid path observation")
    unknown=int((values<0).sum())
    occupied=int((values==1).sum())
    free=int((values==0).sum())
    n=len(values)
    return dict(free=free,occupied=occupied,unknown=unknown,observed=free+occupied,
        route_cells=n,occupied_fraction_lower=occupied/n,
        occupied_fraction_upper=(occupied+unknown)/n,
        observed_occupied_fraction=occupied/(free+occupied) if free+occupied else None)


def aggregate(rows):
    out={}
    for method in ("shortest","proximity","recorded_history"):
        r=[q["methods"][method] for q in rows]
        counts={k:sum(v["later"][k] for v in r) for k in ("free","occupied","unknown","route_cells")}
        n=counts["route_cells"]
        out[method]=dict(**counts,queries=len(r),mean_steps=float(np.mean([v["steps"] for v in r])),
            occupied_fraction_lower=counts["occupied"]/n,
            occupied_fraction_upper=(counts["occupied"]+counts["unknown"])/n,
            routes_with_observed_occupancy=sum(v["later"]["occupied"]>0 for v in r),
            routes_with_any_unknown=sum(v["later"]["unknown"]>0 for v in r))
    return out


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=False)
    report=dict(passed=False,contribution="C03",physical_robot_trials=0,
        scope="offline point-robot routes on actual recorded scan maps; later scan-derived occupancy labels, not collision or human-safety labels",
        fit_session="dynamics_0",test_session="lt_changes_0",seed=SEED,
        queries_per_eligible_window=QUERIES,weight=WEIGHT,minimum_distance_cells=MIN_DISTANCE,
        same_site=True,clock_sync_validated=False,extrinsics_validated=False,
        independent_collision_labels=False,synthetic_obstacles=False,windows=[],routes=[])
    try:
        paths,sources,license_id=acquire(args.data)
        report.update(sources=sources,source_license=license_id)
        mapping=read_poses(paths["mapping_gt"])
        xy=np.asarray([p[1][:2] for p in mapping])
        lower=np.floor(xy.min(0)-10)
        upper=np.ceil(xy.max(0)+10)
        w,h=(int(np.ceil(v/.2)) for v in upper-lower)
        if w*h>500000:
            raise ValueError("oversized grid")
        meta=OccupancyGridMetadata(w,h,.2,float(lower[0]),float(lower[1]),"public_gt")
        report["geometry"]=dict(width=w,height=h,resolution_m=.2,origin_xy_m=lower.tolist())
        sessions={}
        for seq in ("dynamics_0","lt_changes_0"):
            windows,counts,summaries=reconstruct_windows(paths[seq+"_bag"],read_poses(paths[seq+"_gt"]),meta)
            sessions[seq]=windows
            report[seq]=dict(scan_counts=counts,windows=summaries)
        train=examples(sessions["dynamics_0"])
        model=fit_history(train)
        report["model"]=model
        test=sessions["lt_changes_0"]
        # All eligible decision windows, including missing later observations.
        for t in sorted(test):
            if t-1 not in test or min(test[t][1],test[t-1][1])<MIN_SCANS:
                report["windows"].append(dict(window=int(t),status="missing_prior_or_current_support"))
                continue
            routes,blocker=plan_window(test[t][0],test[t-1][0],model,SEED+int(t))
            report["windows"].append(dict(window=int(t),planned=len(routes),blocker=blocker))
            # Only after all paths for this window have been fixed, obtain outcome.
            later=test[t+1][0] if t+1 in test and test[t+1][1]>=MIN_SCANS else np.full((h,w),-1)
            for route in routes:
                route["window"]=int(t)
                for method in route["methods"].values():
                    method["later"]=score_path(method["path"],later)
                route["paired_later_fraction_bounds"]={
                    name:paired_fraction_bounds(route["methods"][name]["path"],
                        route["methods"]["shortest"]["path"],later)
                    for name in ("proximity","recorded_history")}
                report["routes"].append(route)
        if not report["routes"]:
            raise ValueError("no valid paired queries")
        report["metrics"]=aggregate(report["routes"])
        report["paired_observation_diagnostics"]={}
        for name in ("proximity","recorded_history"):
            rows=[r["paired_later_fraction_bounds"][name] for r in report["routes"]]
            report["paired_observation_diagnostics"][name]=dict(
                query_count=len(rows),
                mean_delta_lower=float(np.mean([v["delta_lower"] for v in rows])),
                mean_delta_upper=float(np.mean([v["delta_upper"] for v in rows])),
                directions={key:sum(v["direction"]==key for v in rows)
                            for key in ("lower","higher","equal","unresolved")},
                scope="mean of per-query identification bounds; conservative across repeated windows; not confidence intervals")
        if not report["metrics"]["shortest"]["occupied"]+report["metrics"]["shortest"]["free"]:
            raise ValueError("no decisive later observations on baseline routes")
        report["passed"]=True
    except (OSError,ValueError,RuntimeError,AssertionError) as exc:
        report["blocker"]=f"{type(exc).__name__}: {exc}"
    finally:
        (args.out/"report.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
        print(json.dumps({k:v for k,v in report.items() if k not in ("routes","windows","dynamics_0","lt_changes_0")},allow_nan=False))
    return 0 if report["passed"] else 1


if __name__=="__main__":
    raise SystemExit(main())
