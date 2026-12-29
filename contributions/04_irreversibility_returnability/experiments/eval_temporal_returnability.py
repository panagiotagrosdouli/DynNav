"""C04 temporal graph returnability bounds using real recorded scan windows."""
from __future__ import annotations

import argparse
import json
import sys
from collections import deque
from pathlib import Path

import numpy as np
from scipy.ndimage import label

ROOT=Path(__file__).resolve().parents[3]
for p in (ROOT,ROOT/"experiments/c00_recorded_history",ROOT/"contributions/04_irreversibility_returnability/code"):
    sys.path.insert(0,str(p))
from dynnav.mapping.occupancy_grid import OccupancyGridMetadata
from returnability_map import compute_return_cost_grid

from experiments.c00_recorded_history.evaluate import acquire, read_poses, reconstruct_windows

CROSS=np.array([[0,1,0],[1,1,1],[0,1,0]])
SEED=20261215
ANCHORS=4

def bfs(mask,base):
    d=np.full(mask.shape,-1,dtype=int)
    if not mask[base]:
        return d
    d[base]=0
    q=deque([base])
    h,w=mask.shape
    while q:
        y,x=q.popleft()
        for v in ((y-1,x),(y+1,x),(y,x-1),(y,x+1)):
            if 0<=v[0]<h and 0<=v[1]<w and mask[v] and d[v]<0:
                d[v]=d[y,x]+1
                q.append(v)
    return d

def verified_distance(mask,anchor):
    actual=compute_return_cost_grid(mask,np.zeros(mask.shape),anchor)
    reference=bfs(mask,anchor)
    if not np.array_equal(actual<5e8,reference>=0) or not np.array_equal(actual[reference>=0],reference[reference>=0]):
        raise AssertionError("C04 native Dijkstra disagrees with BFS")
    return reference

def select_anchors(current,seed):
    comp,n=label(current==0,structure=CROSS)
    if not n:
        return []
    sizes=np.bincount(comp.ravel());sizes[0]=0
    cells=np.argwhere(comp==int(np.argmax(sizes)))
    if len(cells)<2:
        return []
    rng=np.random.default_rng(seed)
    return [tuple(map(int,cells[i])) for i in rng.choice(len(cells),min(ANCHORS,len(cells)),replace=False)]

def compare(current,later,anchor):
    if current.shape!=later.shape or not all(np.isin(a,(-1,0,1)).all() for a in (current,later)):
        raise ValueError("invalid observed grids")
    prior=current==0
    # Fixed prior observed-free domain: do not infer new traversable corridors.
    lower=prior&(later==0)
    upper=prior&(later!=1)
    before=verified_distance(prior,anchor)
    lo=verified_distance(lower,anchor)
    hi=verified_distance(upper,anchor)
    base=before>=0
    if np.any((lo>=0)&(hi<0)) or np.any((hi>=0)&~base):
        raise AssertionError("graph inclusion violated")
    known=(lo>=0)&base
    lost=base&(hi<0)
    ambiguous=base&(hi>=0)&(lo<0)
    if int(known.sum()+lost.sum()+ambiguous.sum())!=int(base.sum()):
        raise AssertionError("partition mismatch")
    # Distances in subgraphs cannot decrease.
    if np.any(lo[known]<before[known]) or np.any(hi[hi>=0]<before[hi>=0]):
        raise AssertionError("return distance decreased in restricted graph")
    return dict(anchor_yx=list(anchor),anchor_later_label=int(later[anchor]),
        prior_reachable=int(base.sum()),confirmed_graph_reachable=int(known.sum()),
        unreachable_even_optimistic=int(lost.sum()),unknown_dependent=int(ambiguous.sum()),
        later_occupied_in_prior_component=int((base&(later==1)).sum()),
        mean_added_steps_confirmed=float((lo[known]-before[known]).mean()) if known.any() else None)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args();args.out.mkdir(parents=True,exist_ok=False)
    report=dict(contribution="C04",passed=False,physical_robot_trials=0,
        scope="observed temporal graph returnability bounds within prior free domain, not actual return feasibility or causal closure",
        seed=SEED,anchors_per_window=ANCHORS,clock_sync_validated=False,
        extrinsics_validated=False,action_triggered_change_observed=False,sessions={})
    try:
        paths,sources,license_id=acquire(args.data)
        report.update(sources=sources,source_license=license_id)
        mapping=read_poses(paths["mapping_gt"])
        xy=np.asarray([p[1][:2] for p in mapping])
        lower=np.floor(xy.min(0)-10);upper=np.ceil(xy.max(0)+10)
        w,h=(int(np.ceil(v/.2)) for v in upper-lower)
        if w*h>500000: raise ValueError("oversized grid")
        meta=OccupancyGridMetadata(w,h,.2,float(lower[0]),float(lower[1]),"public_gt")
        report["geometry"]=dict(width=w,height=h,resolution_m=.2,origin_xy_m=lower.tolist())
        for seq in ("dynamics_0","lt_changes_0"):
            windows,counts,summaries=reconstruct_windows(paths[seq+"_bag"],read_poses(paths[seq+"_gt"]),meta)
            result=dict(scan_counts=counts,windows=summaries,comparisons=[],skipped=[])
            report["sessions"][seq]=result
            for t in sorted(windows):
                current,n=windows[t]
                if n<4:
                    result["skipped"].append(dict(window=int(t),reason="insufficient current scans"))
                    continue
                anchors=select_anchors(current,SEED+int(t))
                if not anchors:
                    result["skipped"].append(dict(window=int(t),reason="no connected free pair"))
                    continue
                # Select anchors first; absent later evidence remains unknown.
                future=windows[t+1][0] if t+1 in windows and windows[t+1][1]>=4 else np.full(current.shape,-1)
                for anchor in anchors:
                    result["comparisons"].append(dict(window=int(t),**compare(current,future,anchor)))
            rows=result["comparisons"]
            if not rows: raise ValueError("no anchor comparisons: "+seq)
            result["totals"]={k:sum(r[k] for r in rows) for k in (
                "prior_reachable","confirmed_graph_reachable","unreachable_even_optimistic","unknown_dependent")}
            result["anchor_comparisons"]=len(rows)
            result["anchors_with_observed_graph_loss"]=sum(r["unreachable_even_optimistic"]>0 for r in rows)
        report["passed"]=True
    except (OSError,ValueError,RuntimeError) as exc:
        report["blocker"]=f"{type(exc).__name__}: {exc}"
    finally:
        (args.out/"report.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
        print(json.dumps({k:v for k,v in report.items() if k!="sessions"},allow_nan=False))
    return 0 if report["passed"] else 1

if __name__=="__main__":
    raise SystemExit(main())
