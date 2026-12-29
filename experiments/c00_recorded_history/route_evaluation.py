"""Separate prospective route diagnostic on actual C00 scan-derived windows.

The frozen observational ablation remains unchanged. Neither the empty-hazard
C00 control nor the learned cell risk constitutes a causal closure model.
"""
from collections import deque

import numpy as np
from dynnav.core import GridMap as ProbabilityGrid
from dynnav.core import Pose
from dynnav.planners.commitment_aware_astar import CommitmentPlannerMode, commitment_aware_astar
from dynnav.planners.grid_map import GridMap
from dynnav.planning import RiskAwareAStar

try:
    from .history_core import fit_predict
except ImportError:
    from history_core import fit_predict


TILE=20
MIN_COMPONENT=4
MIN_SCANS=4


def distances(mask,start):
    h,w=mask.shape
    x,y=start
    if not (0<=x<w and 0<=y<h and mask[y,x]):
        return {}
    d={start:0}
    queue=deque([start])
    while queue:
        x,y=queue.popleft()
        for nx,ny in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
            if 0<=nx<w and 0<=ny<h and mask[ny,nx] and (nx,ny) not in d:
                d[nx,ny]=d[x,y]+1
                queue.append((nx,ny))
    return d


def choose_query(prev,cur):
    """Choose one deterministic tile/component using only past/current data."""
    best=None
    h,w=cur.shape
    for y0 in range(0,h,TILE):
        for x0 in range(0,w,TILE):
            mask=(prev[y0:y0+TILE,x0:x0+TILE]>=0)&(cur[y0:y0+TILE,x0:x0+TILE]==0)
            seen=set()
            for y,x in np.argwhere(mask):
                start=(int(x),int(y))
                if start in seen:
                    continue
                d=distances(mask,start)
                seen.update(d)
                if len(d)>=MIN_COMPONENT and (best is None or len(d)>best[0]):
                    goal=max(d,key=lambda c:(d[c],c))
                    best=(len(d),x0,y0,mask,start,goal)
    return best


def future_diagnostic(future,path,start,goal):
    labels=[int(future[y,x]) for x,y in path]
    return dict(observed_free=sum(v==0 for v in labels),observed_occupied=sum(v==1 for v in labels),
                unknown=sum(v==-1 for v in labels),
                return_known_free=start in distances(future==0,goal),
                return_possible_in_observed_grid=start in distances(future!=1,goal))


def evaluate_routes(train,windows):
    queries=[]
    skips=[]
    for t in sorted(windows):
        # Presence/scan count of future window never enters endpoint selection.
        if any(k not in windows or windows[k][1]<MIN_SCANS for k in (t-1,t)):
            continue
        prev,cur=windows[t-1][0],windows[t][0]
        selected=choose_query(prev,cur)
        if selected is None:
            skips.append(dict(window=int(t),reason="no eligible connected component"))
            continue
        n,x0,y0,mask,start,goal=selected
        h,w=mask.shape
        y,x=np.where(mask)
        ids=(y+y0)*cur.shape[1]+x+x0
        # Dummy labels are unused by prediction; future labels cannot enter this input.
        pred,_=fit_predict(train,np.column_stack([np.full(len(ids),t,dtype=int),ids,
                         prev[y+y0,x+x0],np.zeros(len(ids),dtype=int)]),cur.size)
        obstacles=[(int(cx),int(cy)) for cy,cx in np.argwhere(~mask)]
        model=GridMap.from_obstacles(w,h,obstacles)
        static=commitment_aware_astar(model,start,goal,safe_cells={start},
                                      mode=CommitmentPlannerMode.HISTORY_AWARE)
        if not static.success:
            raise RuntimeError("C00 static control failed on connected query")
        paths={"c00_empty_hazard_control":list(static.path)}
        for name in ("cell_only","cell_and_history"):
            probability=np.ones(mask.shape,dtype=float)
            # Scale by 0.9 solely to keep all eligible cells traversable under
            # the prototype's fixed 0.98 occupancy cutoff; not calibration.
            probability[y,x]=.9*pred[name]
            planner=RiskAwareAStar(risk_weight=4.,returnability_weight=0.,estimate_recoverability=False)
            trajectory,metrics=planner.plan(ProbabilityGrid(probability),Pose(*start),Pose(*goal))
            if not metrics.path_found:
                raise RuntimeError("risk route failed on connected query")
            paths[name]=[(p.x,p.y) for p in trajectory.poses]
        query=dict(window=int(t),tile_origin_xy=[x0,y0],component_cells=n,start=start,goal=goal,
                   c00_activated_hazards=static.activated_closure_count,methods={})
        for name,path in paths.items():
            if path[0]!=start or path[-1]!=goal or not all(mask[cy,cx] for cx,cy in path):
                raise RuntimeError("invalid route")
            row=dict(path=path,steps=len(path)-1)
            if t+1 in windows and windows[t+1][1]>=MIN_SCANS:
                # The full later map is used only after fixing the paths; not
                # restricted to the tile, so detours outside it remain possible.
                translated=[(cx+x0,cy+y0) for cx,cy in path]
                row["future_observation"]=future_diagnostic(windows[t+1][0],translated,
                    (start[0]+x0,start[1]+y0),(goal[0]+x0,goal[1]+y0))
            else:
                row["future_observation"]=None
            query["methods"][name]=row
        queries.append(query)
    scored=sum(q["methods"]["cell_only"]["future_observation"] is not None for q in queries)
    return dict(passed=bool(queries) and scored>0,queries=queries,skips=skips,scored_queries=scored,
                tile_size=TILE,minimum_component=MIN_COMPONENT,physical_dynnav_trials=0,
                causal_hazard_labels=False,core_planner_executed=bool(queries),
                scope="C00 empty-hazard negative control and separate observational history-risk A*; later scan-derived connectivity bounds, not actual return feasibility or action-triggered hazard validation")
