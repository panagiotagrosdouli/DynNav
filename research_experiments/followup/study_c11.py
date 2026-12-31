#!/usr/bin/env python3
"""Does a room map stop C11 from accepting goals in the wrong room? Simulation only.

    python research_experiments/followup/study_c11.py --out results/followup_c11
    python research_experiments/followup/study_c11.py --out /tmp/dev --split development --units 20
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "replicated"))
from study import REGIONS, analyse, generator, load, verdict  # noqa: E402

SPLITS = {"final": 40_000_000, "development": 50_000_000}
ROOMS, SIDE, GOALS = 5, 4.0, 100
KINDS = ["good", "good", "good", "forbidden", "unlisted", "off_image", "too_far", "wrong_room", "wrong_room"]


def unit(seed: int):
    module, rng = load("11_vlm_navigation_agent/vlm_goal_validator.py"), generator("C11", seed)
    truth = rng.choice(REGIONS, (ROOMS, ROOMS))
    known = np.where(rng.random(truth.shape) < 0.05, rng.choice(REGIONS, truth.shape), truth)
    known = np.where(rng.random(truth.shape) < 0.10, "", known)

    def lookup(labels, point):
        i, j = (int(np.floor(v / SIDE)) for v in point)
        return str(labels[i, j]) or None if 0 <= i < ROOMS and 0 <= j < ROOMS else None

    robot = np.full(2, ROOMS * SIDE / 2)
    kinds, plain, mapped = [], [], []
    for _ in range(GOALS):
        kind = str(rng.choice(KINDS))
        while True:
            reach = rng.uniform(8.5, 14) if kind == "too_far" else rng.uniform(1, 7)
            angle = rng.uniform(0, 2 * np.pi)
            place = robot + reach * np.array([np.cos(angle), np.sin(angle)])
            if kind == "too_far" or lookup(truth, place):
                break
        region = lookup(truth, place) or "room"
        if kind == "wrong_room":
            region = str(rng.choice([r for r in REGIONS if r != region]))
        region = {"forbidden": "stairs", "unlisted": "balcony"}.get(kind, region)
        goal = dict(description=f"go to the {region}", region_label=region,
                    confidence=float(np.clip(rng.normal(0.72 if kind == "good" else 0.62, 0.15), 0, 1)),
                    pixel_hint=(int(rng.integers(640)) + (640 if kind == "off_image" else 0), int(rng.integers(480))),
                    image_shape=(480, 640), metric_waypoint=tuple(place + rng.normal(0, 0.3, 2)), robot_xy=tuple(robot))
        accept = module.GoalDecision.ACCEPT
        kinds.append(kind)
        plain.append(module.validate_vlm_goal(**goal).decision == accept)
        mapped.append(module.validate_vlm_goal(**goal, region_at=lambda p: lookup(known, p)).decision == accept)
    kinds, plain, mapped = np.array(kinds), np.array(plain), np.array(mapped)
    good, wrong = kinds == "good", kinds == "wrong_room"

    def balanced(accepted):
        return float((accepted[good].mean() + (~accepted[~good]).mean()) / 2)

    return balanced(mapped), balanced(plain), {
        "wrong_room_accepted": float(mapped[wrong].mean()), "wrong_room_accepted_without_map": float(plain[wrong].mean()),
        "good_accepted": float(mapped[good].mean()), "good_accepted_without_map": float(plain[good].mean())}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--split", choices=SPLITS, default="final")
    parser.add_argument("--units", type=int, help="development only")
    args = parser.parse_args()
    if args.split == "final" and args.units:
        parser.error("the final split runs the whole registered protocol")
    raw = (HERE / "protocol_c11.yaml").read_bytes()
    plan = yaml.safe_load(raw)["C11"]
    units = [unit(SPLITS[args.split] + k) for k in range(args.units or plan["units"])]
    row = analyse(np.array([u[0] for u in units]), np.array([u[1] for u in units]), plan["better"])
    row["p_holm"] = row["p_two_sided"]  # a single test
    row["verdict"] = verdict(row, plan["better"])
    if row["verdict"] == "supported" and abs(row["difference"]) < plan["useful"]:
        row["verdict"] = "supported, too small to matter"
    row["secondary_means"] = {k: float(np.mean([u[2][k] for u in units])) for k in units[0][2]}
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "summary.json").write_text(json.dumps(
        {"evidence_level": "simulation", "split": args.split, "protocol_sha256": hashlib.sha256(raw).hexdigest(),
         "result": row, "units": units}, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(row, indent=2))


if __name__ == "__main__":
    main()
