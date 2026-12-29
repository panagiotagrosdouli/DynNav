"""Compare two complete C22 pilot reports without implying a causal efficacy estimate."""
import argparse
import json
from pathlib import Path

import numpy as np


def compare(curriculum, fixed):
    roots = [Path(curriculum), Path(fixed)]
    rows = [json.loads((p/"research.json").read_text()) for p in roots]
    for row, strategy, distances in zip(rows, ("curriculum", "fixed_target"), ([.18,.36,.54],[.54]*3), strict=False):
        train = [b for b in row["blocks"] if b["training"]]
        evaluation = [b for b in row["blocks"] if not b["training"]]
        if (row.get("id") != "C22" or row.get("strategy") != strategy or row.get("passed") is not True
                or row.get("physical_robot_trials") != 0 or row.get("training_steps") != 24
                or row.get("optimizer_updates") != 3 or row.get("evaluation_steps") != 8
                or [b["goal_distance_m"] for b in train] != distances
                or len(evaluation) != 1 or evaluation[0]["goal_distance_m"] != .54
                or evaluation[0]["goal_angle_offset_rad"] != .45
                or len(row["steps"]) != 32 or sum(s["training"] for s in row["steps"]) != 24):
            raise ValueError("incomplete or incompatible pilot evidence")
    protocols=[row.get("feedback_protocol") for row in rows]
    if protocols[0]!=protocols[1]:
        raise ValueError("feedback protocols differ")
    if rows[0]["configuration"] != rows[1]["configuration"] or rows[0]["seed"] != rows[1]["seed"]:
        raise ValueError("training configurations differ")
    with np.load(roots[0]/"initial.npz",allow_pickle=False) as a, np.load(roots[1]/"initial.npz",allow_pickle=False) as b:
        if not a.files or set(a.files) != set(b.files) or not all(np.array_equal(a[k],b[k]) for k in a.files):
            raise ValueError("initial weights differ")
    metrics = {}
    for row in rows:
        ev = row["blocks"][-1]
        metrics[row["strategy"]] = {k:ev[k] for k in ("final_goal_distance_m","progress_m","return_sum","start_odom_xy")}
    return dict(passed=True, matched_training_steps=24, matched_updates=3, matched_initial_weights=True,
                feedback_protocol=protocols[0],
                evaluation=metrics, curriculum_minus_fixed_progress_m=metrics["curriculum"]["progress_m"]-metrics["fixed_target"]["progress_m"],
                scope="Descriptive comparison only; one seed, same world, no within-arm reset, different evaluation start states; no causal or generalization claim.",
                physical_robot_trials=0)


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("curriculum",type=Path)
    p.add_argument("fixed",type=Path)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    result=compare(a.curriculum,a.fixed)
    a.out.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(json.dumps(result,allow_nan=False))
