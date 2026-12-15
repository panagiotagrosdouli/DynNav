"""C19 Hermes: contribution-owned, read-only simulation diagnostic."""
from pathlib import Path
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[2]))
sys.path.insert(0,str(HERE.parents[2]/"scripts/dedicated_robot"))
sys.path.insert(0,str(HERE.parent))
from local_research_inputs import run, scan_arrays
def evaluate(rows,clearance):
    import math
    from scipy.ndimage import distance_transform_edt,label
    from llm_mission_planner import LLMMissionPlanner,LLMPlannerConfig
    from mission_plan_evaluator import MissionPlanExpectation,evaluate_mission_plan
    m=rows[0]; grid=m["grid"]; res=float(m["resolution"])
    if not np.isfinite(res) or res<=0 or not np.isfinite(m["origin"]).all():
        raise ValueError("invalid map geometry")
    ox,oy,_,qx,qy,qz,qw=m["origin"]
    if abs(qx)>1e-5 or abs(qy)>1e-5 or abs(qz*qz+qw*qw-1)>1e-5:
        raise ValueError("nonplanar map origin")
    yaw=2*math.atan2(qz,qw)
    # Conservative grid-local erosion; unknown and border are nonfree.
    free=grid==0
    dist=distance_transform_edt(np.pad(free,1,constant_values=False))[1:-1,1:-1]*res
    clear=free&(dist>=clearance+res*math.sqrt(2))
    labels,n=label(clear,structure=np.array([[0,1,0],[1,1,1],[0,1,0]]))
    if not n:
        raise ValueError("no observed-free clearance component")
    sizes=np.bincount(labels.ravel());sizes[0]=0
    cells=np.argwhere(labels==int(sizes.argmax()))
    if len(cells)<2:
        raise ValueError("insufficient cells for two zones")
    first=cells[0]
    second=cells[np.argmax(np.sum((cells-first)**2,axis=1))]
    def world(cell):
        y,x=(cell+.5)*res
        return (float(ox+x*math.cos(yaw)-y*math.sin(yaw)),float(oy+x*math.sin(yaw)+y*math.cos(yaw)))
    zones={"zone_a":world(first),"zone_b":world(second)}
    planner=LLMMissionPlanner(LLMPlannerConfig(known_zones=list(zones)))
    instruction="Go to zone_a then zone_b"
    mission=planner._keyword_fallback(instruction)
    expectation=MissionPlanExpectation(instruction,("zone_a","zone_b"),("zone_a","zone_b"))
    result=evaluate_mission_plan(mission,expectation,zones).to_dict()
    if result["execution_ready"] and result["exact_sequence_match"]:
        planner.resolve_to_metric(mission,zones)
    return dict(passed=result["execution_ready"] and result["exact_sequence_match"],
                declared_zone_cells=[first.tolist(),second.tolist()],zones_map_xy=zones,
                evaluation=result,resolved_waypoints=[w.metric_xy for w in mission.waypoints],
                scope="Hermes live SLAM clearance-component zones with declared labels; offline keyword fallback, not LLM inference or executable path safety")


if __name__=="__main__":
    raise SystemExit(run("C19","map",evaluate))
