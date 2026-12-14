"""Executed numerical differential-drive simulation, NOT ROS/Gazebo or hardware.
Perfect grid and pose feedback; synthetic C02 packet and risk scores.
"""
from dataclasses import replace
from importlib import import_module
import argparse
import json
import math
from pathlib import Path

import numpy as np
from shapely.geometry import LineString, box
from shapely.ops import unary_union

root = "contributions.05_safe_mode_navigation.code."
grid_source = import_module(root + "grid_candidate_source")
mission = import_module(root + "mission_pair_producer")
ingress = import_module(root + "pair_ingress")
paired = import_module(root + "paired_supervisor")
c05 = import_module(root + "safe_mode_controller")

RES, DT, H, W = 0.25, 0.05, 13, 41
BASE, GOAL = (6, 4), (6, 36)
RADIUS, WHEELBASE = 0.18, 0.30
CLOSE, REOPEN, DURATION = 10.0, 17.0, 35.0


def center(cell):
    r, c = cell
    return np.array([(c + 0.5)*RES, (r + 0.5)*RES])


def world(closed):
    free = np.ones((H, W), dtype=bool)
    free[[0, -1], :] = False
    free[:, [0, -1]] = False
    free[:, 16] = False
    if not closed:
        free[4:9, 16] = True
    obstacles = unary_union([box(c*RES, r*RES, (c+1)*RES, (r+1)*RES)
                             for r, c in np.argwhere(~free)])
    return free, obstacles


def run(case, ablate_return=False):
    cfg = mission.Config("numeric-demo", "map")
    producer = mission.MissionPairProducer(cfg)
    consumer = ingress.PairIngress(paired.PairedSupervisor(c05.SafeModeController(), 2),
                                   cfg.context_id)
    pos = center(BASE)
    goal = center(GOAL)
    yaw, left, right = 0.0, 0.0, 0.0
    scale, mode, reason = 0.0, "EMERGENCY_STOP", "startup"
    path, rows, plans = (), [], []
    distance, closed_distance = 0.0, 0.0
    min_clearance, collisions, reached = math.inf, 0, None
    worlds = {closed: world(closed) for closed in (False, True)}
    seq = 0
    for k in range(int(DURATION/DT)):
        t = round(k*DT, 9)
        closed = case != "open" and t >= CLOSE and (case == "permanent" or t < REOPEN)
        free, obstacles = worlds[closed]
        if k % 10 == 0:
            seq += 1
            cell = (int(pos[1]/RES), int(pos[0]/RES))
            risk = np.full(free.shape, 0.1)
            risk[~free] = 1.0
            candidates = grid_source.generate(free, risk, cell, GOAL, RES,
                                              clearance_floor_m=0.3)
            now = t+1.0
            packet = mission.route.Packet(True, 0.1, now, 1.0, True)
            snap = mission.Snapshot(cfg.context_id, cfg.frame_id, seq, seq, now, now,
                                    packet, candidates, W, H, free.ravel(),
                                    np.zeros(H*W), BASE, cell)
            result = producer.process(snap, now)
            pair = result.pair
            if pair is None:
                raise RuntimeError(result.reason)
            original_cost = pair.return_cost
            if ablate_return and pair.return_valid:
                pair = replace(pair, return_cost=0.0)
            receipt = consumer.receive(pair, now)
            output = receipt.decision.output
            scale, mode, reason = output.speed_scale, output.state.value, receipt.decision.reason
            selected = (result.route_result or {}).get("metrics", {}).get("method")
            path = next((c.path_rc for c in candidates if c.name == selected), ())
            plans.append(dict(t=t, x=float(pos[0]), y=float(pos[1]), mode=mode,
                              return_cost=original_cost, return_reachable=pair.return_valid and original_cost < pair.unreachable_cost,
                              risk_valid=pair.risk_valid, reason=reason, selected=selected))
        else:
            output = consumer.poll(t+1.0).decision.output
            scale, mode = output.speed_scale, output.state.value
        error = float(np.linalg.norm(goal-pos))
        target = center(path[1] if len(path) > 1 else path[0]) if path else pos
        delta = target-pos
        desired = math.atan2(delta[1], delta[0]) if np.linalg.norm(delta) > 1e-9 else yaw
        angle = math.atan2(math.sin(desired-yaw), math.cos(desired-yaw))
        v_cmd = min(0.65, 2*error)*scale*max(0.0, math.cos(angle)) if path and error > 0.08 else 0.0
        w_cmd = float(np.clip(3*angle, -1.5, 1.5))*scale if path and error > 0.08 else 0.0
        # First-order wheel response with bounded acceleration; midpoint integration.
        targets = (v_cmd-WHEELBASE*w_cmd/2, v_cmd+WHEELBASE*w_cmd/2)
        left += float(np.clip(targets[0]-left, -1.5*DT, 1.5*DT))
        right += float(np.clip(targets[1]-right, -1.5*DT, 1.5*DT))
        v, omega = (left+right)/2, (right-left)/WHEELBASE
        new = pos + v*DT*np.array([math.cos(yaw+omega*DT/2), math.sin(yaw+omega*DT/2)])
        clearance = LineString([pos, new]).distance(obstacles)-RADIUS
        min_clearance = min(min_clearance, clearance)
        if clearance <= 0:
            collisions += 1
            # Report contact and terminate the run rather than pass through walls.
            rows.append(dict(t=t, x=float(pos[0]), y=float(pos[1]), speed=float(v),
                             mode=mode, closed=closed, clearance=float(clearance)))
            break
        step = float(np.linalg.norm(new-pos))
        distance += step
        closed_distance += step if closed else 0.0
        pos, yaw = new, yaw+omega*DT
        if reached is None and np.linalg.norm(goal-pos) <= 0.08:
            reached = t+DT
        rows.append(dict(t=round(t+DT, 9), x=float(pos[0]), y=float(pos[1]), speed=float(v),
                         mode=mode, closed=closed, clearance=float(clearance)))
    return dict(case=case, ablate_return=ablate_return, reached_s=reached,
                distance_m=distance, distance_while_closed_m=closed_distance,
                min_swept_clearance_m=min_clearance, collision_steps=collisions,
                stop_duration_s=sum(r["mode"] == "EMERGENCY_STOP" for r in rows)*DT,
                final_xy=pos.tolist(), plans=plans, rows=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    results = [run(case, ablate) for case in ("open", "permanent", "reopens")
               for ablate in (False, True)]
    report = dict(scope=__doc__, dt_s=DT, close_s=CLOSE, reopen_s=REOPEN,
                  duration_s=DURATION, robot_radius_m=RADIUS, wheelbase_m=WHEELBASE,
                  resolution_m=RES, cases=results)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, allow_nan=False)+"\n")
    print(json.dumps([{k:v for k,v in r.items() if k not in ("rows", "plans")}
                      for r in results], indent=2))


if __name__ == "__main__":
    main()
