"""Contribution-native planners for an explicit, known synthetic Gazebo map."""
from __future__ import annotations

import importlib.util
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/research_fleet"))
from fleet_common import bridge_config, registry, world

IDS = "C01,C03,C04,C07,C02,C06,C09,C17,C26,C08,C13,C14,C16,C25,C19"
STEP = .42
START = (2, 2)
OBSTACLE = (4, 2)


def module(path, alias):
    p = ROOT / path
    sys.path.insert(0, str(p.parent))
    spec = importlib.util.spec_from_file_location(alias, p)
    m = importlib.util.module_from_spec(spec)
    sys.modules[alias] = m
    spec.loader.exec_module(m)
    return m


def known_grid():
    grid = np.zeros((9, 9), dtype=np.int32)
    # Inflate the known physical box by one grid step in each cardinal direction.
    x, y = OBSTACLE
    for dx, dy in ((0, 0), (0, 1), (0, -1), (-1, 0), (1, 0)):
        grid[y + dy, x + dx] = 1
    return grid


def point(cell):
    return [(cell[0] - START[0]) * STEP, (cell[1] - START[1]) * STEP]


def plans():
    grid = known_grid()
    out = {}
    c01 = module("contributions/01_learned_astar/code/ergo_optimal.py", "mission_c01")
    atlas = module("scripts/research_missions/atlas_checkpoint.py", "atlas_checkpoint")
    out["C01"] = atlas.plan(c01, grid, START, (6, 2))
    c03 = module("contributions/03_belief_risk_planning/code/belief_space_planner.py", "mission_c03")
    b = c03.belief_astar(grid, START, (6, 3), lambda_uncert=2.0)
    if not b["found"]:
        raise RuntimeError("C03 did not find a path")
    out["C03"] = dict(path=b["path"], details={"method": "original belief-space A* with declared synthetic additive covariance", "cost": b["cost"], "expansions": b["expansions"], "final_uncertainty": b["final_uncertainty"]})
    c04m = module("contributions/04_irreversibility_returnability/code/returnability_map.py", "mission_c04_map")
    c04 = module("contributions/04_irreversibility_returnability/code/returnability_planner.py", "mission_c04_planner")
    free = grid == 0
    I = np.zeros_like(grid, dtype=float)
    I[1:4, 5:7] = .9  # declared synthetic high-risk patch
    rc = c04m.compute_return_cost_grid(free, I, START[::-1], c04m.ReturnabilityConfig(tau=.85))
    R = c04m.normalize_returnability(rc)
    goal = (5, 4)
    forward = c04.astar_soft_I_R(free, I, R, START[::-1], goal[::-1], tau_cap=.85)
    back = c04.astar_soft_I_R(free, I, R, goal[::-1], START[::-1], tau_cap=.85)
    if not forward.success or not back.success:
        raise RuntimeError("C04 outward or return plan unavailable")
    outward = [tuple(x[::-1]) for x in forward.path]
    inward = [tuple(x[::-1]) for x in back.path]
    out["C04"] = dict(path=outward + inward[1:], outbound_index=len(outward)-1, details={"method": "original hard-capped returnability map and soft I/R A*", "outward_cost": forward.cost, "return_cost": back.cost, "return_map_cost": float(rc[goal[::-1]]), "max_I": max(forward.max_I, back.max_I)})
    c07 = module("contributions/07_next_best_view/code/nbv_scoring.py", "mission_c07")
    candidates = []
    candidate_paths = {}
    for name, target in (("north", (2, 5)), ("east", (5, 4)), ("west", (1, 3))):
        result = c01.search(grid, START, target)
        if result.path is None:
            continue
        x, y = target
        # Known-map count is only an expected-view proxy; no unknown map is claimed.
        potential = int(np.sum(grid[max(0,y-2):y+3, max(0,x-2):x+3] == 0))
        length = len(result.path)-1
        candidates.append(c07.ViewCandidate(name, potential, length, .1 if name=="north" else .25, 1/(1+length), 1.0))
        candidate_paths[name] = result.path
    scores = c07.score_candidates(candidates)
    chosen = next(s.name for s in scores if s.selected_by_safe)
    out["C07"] = dict(path=candidate_paths[chosen], details={"method": "original safe NBV scoring; known-map view proxy, not measured information gain", "chosen": chosen, "scores": [s.to_dict() for s in scores]})
    additional = module("scripts/research_missions/additional.py","additional")
    out.update(additional.extra(module,grid,START,STEP,c01))
    feedback = module("scripts/research_missions/feedback.py","mission_feedback")
    for rid,method in feedback.METHODS.items():
        out[rid]=dict(path=c01.search(grid,START,(2,6)).path,details=dict(method=method))
    planner=module("contributions/19_llm_mission_planner/llm_mission_planner.py","mission_llm")
    language=json.loads(Path(__file__).with_name("language.json").read_text())
    spec=language["test"][0]
    parser=planner.LLMMissionPlanner()
    mission=parser._parse_llm_response(spec["instruction"],json.dumps(spec))
    zones={"dock":(2,6),"office":(6,2)}
    if not mission or len(mission.waypoints)!=1 or mission.waypoints[0].label not in zones or mission.confidence<.8:
        raise ValueError("unapproved mission output")
    target=parser.resolve_to_metric(mission,zones).waypoints[0].metric_xy
    out["C19"]=dict(path=c01.search(grid,START,target).path,details=dict(
        method="offline Qwen frozen features and fitted two-zone head",model=language["model"],decision=spec))
    for rid, p in out.items():
        path = p["path"]
        if not path or path[0] != START or any(grid[y,x] != 0 for x,y in path) or any(abs(a[0]-b[0])+abs(a[1]-b[1])!=1 for a,b in zip(path,path[1:], strict=False)):
            raise RuntimeError("Invalid native plan for " + rid)
        p["path"] = [[int(v) for v in c] for c in path]
        p["points_m"] = [point(c) for c in p["path"]]
    return out


def numpy_scalar(value):
    if isinstance(value, np.generic):
        return value.item()
    raise TypeError(f"Cannot encode {type(value).__name__}")


def build(out):
    robots = registry(IDS)
    plan = plans()
    root = ET.fromstring(world(robots))
    w = root.find("world")
    for marker in list(w.findall("model")):
        if marker.get("name", "").startswith("marker_"):
            w.remove(marker)
    for i, robot in enumerate(robots):
        x, y = 6 * (i % 4), 6 * (i // 4)
        dx, dy = point(OBSTACLE)
        w.append(ET.fromstring(f"""<model name="wall_{robot['namespace']}"><static>true</static><pose>{x+dx} {y+dy} .3 0 0 0</pose><link name="box"><collision name="collision"><geometry><box><size>.26 .26 .6</size></box></geometry></collision><visual name="box"><geometry><box><size>.26 .26 .6</size></box></geometry><material><ambient>.8 .35 .1 1</ambient><diffuse>.8 .35 .1 1</diffuse></material></visual></link></model>"""))
    ET.indent(root)
    out.mkdir(parents=True, exist_ok=True)
    (out / "world.sdf").write_text(ET.tostring(root, encoding="unicode")+"\n")
    (out / "bridge.yaml").write_text(json.dumps(bridge_config(robots), indent=2)+"\n")
    (out / "plans.json").write_text(json.dumps(plan, indent=2, allow_nan=False, default=numpy_scalar)+"\n")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    build(parser.parse_args().out)
