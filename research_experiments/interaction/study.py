"""Run the hazard-interaction study (protocol.yaml) and write its tables.

python research_experiments/interaction/study.py --split final --out results/hazard_interaction
"""

from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import io
import json
import math
import platform
import random
import statistics
import subprocess
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import yaml
from dynnav.commitment_hazard import CommitmentClosure, CommitmentHazardModel
from dynnav.experiments.unavoidable_history_benchmark import frozen_unavoidable_scenarios
from dynnav.hazard_interaction import history_plan, memoryless_plan, modular_plan
from dynnav.planners.commitment_aware_astar import CommitmentAwareAStarConfig, commitment_aware_astar
from dynnav.planners.hazard_reliability_astar import (
    HazardReliabilityAStarConfig,
    HazardReliabilityMode,
    hazard_reliability_astar,
)
from dynnav.recoverability_belief import TopologyHazardBelief

from worlds import World, building, mapped

HERE = Path(__file__).parent
PROTOCOL = yaml.safe_load((HERE / "protocol.yaml").read_text())
WEIGHT = float(PROTOCOL["model"]["weight"])
EXPERIMENTS = PROTOCOL["experiments"]


def compare(world: World, weight: float = WEIGHT) -> dict:
    """Plan once with each planner and score every path with the true model."""
    problem = world.problem()
    shortest = modular_plan(problem, world.start, weight, charge=0.0)
    modular = modular_plan(problem, world.start, weight)
    cautious = modular_plan(problem, world.start, weight, cautious=True)
    memoryless = min(modular, cautious, key=lambda plan: plan.objective)
    history = history_plan(problem, world.start, weight)
    row = {"hazards": len(problem.cells), "gap": modular.certificate_gap, "bound": modular.lower_bound}
    for name, plan in (
        ("shortest", shortest),
        ("modular", modular),
        ("cautious", cautious),
        ("memoryless", memoryless),
        ("history", history),
    ):
        row[f"{name}_r"] = plan.return_probability
        row[f"{name}_len"] = plan.length
        row[f"{name}_j"] = plan.objective
        row[f"{name}_active"] = len(plan.active)
    return row


def published_planners(world: World) -> dict:
    """The two planners of the paper, scored on the same problem."""
    problem = world.problem()
    config = CommitmentAwareAStarConfig(recoverability_weight=8.0, max_hazard_cells=20)
    soft = commitment_aware_astar(
        world.grid, world.start, world.goal, safe_cells={world.start}, hazard_model=world.model, config=config
    )
    field = hazard_reliability_astar(
        world.grid,
        world.start,
        world.goal,
        safe_cells={world.start},
        hazard=TopologyHazardBelief(dict(zip(problem.cells, problem.probability, strict=True))),
        mode=HazardReliabilityMode.EXACT_RETURN,
        config=HazardReliabilityAStarConfig(reliability_weight=8.0, max_hazard_cells=20),
    )
    row = {}
    for name, path in (("history_soft", soft.path), ("fixed_field", field.path)):
        row[f"{name}_r"] = problem.return_probability(problem.activated(tuple(path)))
        row[f"{name}_len"] = len(path) - 1
    return row


def suite_job(index: int) -> list[dict]:
    item = frozen_unavoidable_scenarios(count=96)[index]
    world = World(item.name, item.grid, item.start, item.goal, item.model)
    published = published_planners(world)
    return [
        {"world": item.name, "weight": weight, **compare(world, float(weight)), **published}
        for weight in EXPERIMENTS["suite96"]["weights"]
    ]


def building_job(task: tuple) -> dict:
    mechanism, loops, seed = task
    world = building(seed, loops=loops, mechanism=mechanism)
    return {"world": world.name, "mechanism": mechanism, "loops": loops, "seed": seed, **compare(world)}


def map_job(task: tuple) -> dict:
    name, seed = task
    return {"world": f"{name}-{seed}", "map": name, "seed": seed, **compare(mapped(name, seed))}


def learned_job(task: tuple) -> list[dict]:
    loops, seed = task
    world = building(seed, loops=loops, mechanism="remote")
    true = world.problem()
    best = history_plan(true, world.start, WEIGHT).objective
    shortest = modular_plan(true, world.start, WEIGHT, charge=0.0).objective
    rows = []
    for count in EXPERIMENTS["learned"]["observations_per_hazard"]:
        rng = random.Random(f"learned-{seed}-{count}")
        estimate = {
            cell: (sum(rng.random() < p for _ in range(count)) + 1) / (count + 2)
            for cell, p in zip(true.cells, true.probability, strict=True)
        }
        believed = CommitmentHazardModel(
            tuple(CommitmentClosure(c.trigger, c.closure_cell, estimate[c.closure_cell]) for c in world.model.closures)
        )
        problem = world.problem(believed)
        row = {"world": world.name, "loops": loops, "observations": count, "optimum_j": best, "shortest_j": shortest}
        for name, planner in (("memoryless", memoryless_plan), ("history", history_plan)):
            row[f"{name}_j"] = true.objective(planner(problem, world.start, WEIGHT).path, WEIGHT)
        rows.append(row)
    return rows


def drawn_job(task: tuple) -> dict:
    """Close cells at random and test the way back on the grid itself."""
    loops, seed = task
    world = building(seed, loops=loops, mechanism="remote")
    problem = world.problem()
    plans = {
        "shortest": modular_plan(problem, world.start, WEIGHT, charge=0.0),
        "memoryless": memoryless_plan(problem, world.start, WEIGHT),
        "history": history_plan(problem, world.start, WEIGHT),
    }
    rng = random.Random(f"drawn-{seed}")
    draws = EXPERIMENTS["drawn_closures"]["draws"]
    returned = dict.fromkeys(plans, 0)
    for _ in range(draws):
        shut = {i for i, p in enumerate(problem.probability) if rng.random() < p}
        for name, plan in plans.items():
            closed = {problem.cells[i] for i in shut & plan.active} - {world.goal}
            seen, stack = {world.goal}, [world.goal]
            while stack and world.start not in seen:
                for near in world.grid.neighbors4(stack.pop()):
                    if near not in seen and near not in closed:
                        seen.add(near)
                        stack.append(near)
            returned[name] += world.start in seen
    row = {"world": world.name, "draws": draws}
    for name, plan in plans.items():
        row[f"{name}_r"] = plan.return_probability
        row[f"{name}_returned"] = returned[name]
    return row


def scaling_job(task: tuple) -> dict:
    rooms, seed = task
    spec = EXPERIMENTS["scaling"]
    world = building(seed, loops=spec["loops"], mechanism=spec["mechanism"], rooms=rooms)
    row = {"rooms": rooms, "seed": seed, "cells": world.grid.width**2}
    for name in ("modular", "history", "history_blind"):
        problem = world.problem()
        row["hazards"] = len(problem.cells)
        started = time.perf_counter()
        try:
            if name == "modular":
                plan = modular_plan(problem, world.start, WEIGHT)
            else:
                limit = 200_000 if name == "history_blind" else 2_000_000
                plan = history_plan(problem, world.start, WEIGHT, informed=name == "history", max_expanded=limit)
            row[f"{name}_expanded"], row[f"{name}_j"] = plan.expanded, plan.objective
        except RuntimeError:
            row[f"{name}_expanded"], row[f"{name}_j"] = None, None
        row[f"{name}_ms"] = 1000.0 * (time.perf_counter() - started)
    return row


def paired(difference: np.ndarray, strata: np.ndarray | None = None) -> dict:
    """Mean paired difference with bootstrap interval and sign-flip p-value."""
    rng = np.random.default_rng(7)
    difference = np.asarray(difference, float)
    groups = (
        [np.arange(len(difference))] if strata is None else [np.flatnonzero(strata == s) for s in np.unique(strata)]
    )
    boot = np.array([difference[np.concatenate([rng.choice(g, len(g)) for g in groups])].mean() for _ in range(10_000)])
    moving = difference[difference != 0.0]
    flips = (
        [abs((moving * rng.choice((-1.0, 1.0), len(moving))).sum()) for _ in range(10_000)] if len(moving) else [0.0]
    )
    p = (1 + sum(value >= abs(moving.sum()) - 1e-12 for value in flips)) / (len(flips) + 1) if len(moving) else 1.0
    return {
        "worlds": len(difference),
        "mean_difference": float(difference.mean()),
        "ci95": [float(v) for v in np.percentile(boot, (2.5, 97.5))],
        "p": float(p),
        "better": int((difference > 1e-9).sum()),
        "worse": int((difference < -1e-9).sum()),
    }


def wilson(count: int, total: int) -> list[float]:
    z = 1.959963984540054
    centre = (count + z * z / 2) / (total + z * z)
    half = z * math.sqrt(count * (total - count) / total + z * z / 4) / (total + z * z)
    return [centre - half, centre + half]


def column(rows: list[dict], name: str) -> np.ndarray:
    return np.array([row[name] for row in rows], float)


def cell_summary(rows: list[dict]) -> dict:
    regret = column(rows, "memoryless_j") - column(rows, "history_j")
    wrong = int((regret > 1e-9).sum())
    total = len(rows)
    result = {
        "worlds": total,
        "history_needed": wrong,
        "history_needed_share": wrong / total,
        "history_needed_ci95": wilson(wrong, total),
        "modular_suboptimal": int((column(rows, "modular_j") - column(rows, "history_j") > 1e-9).sum()),
        "certified_without_history": int((column(rows, "memoryless_j") - column(rows, "bound") <= 1e-9).sum()),
        "shortest_optimal": int((column(rows, "shortest_j") - column(rows, "history_j") <= 1e-9).sum()),
        "mean_regret_steps": float(regret.mean()),
        "max_regret_steps": float(regret.max()),
    }
    for name in ("shortest", "modular", "cautious", "memoryless", "history", "fixed_field", "history_soft"):
        if f"{name}_r" in rows[0]:
            result[f"{name}_return"] = float(column(rows, f"{name}_r").mean())
            result[f"{name}_length"] = float(column(rows, f"{name}_len").mean())
    return result


def analyse(data: dict[str, list[dict]]) -> dict:
    buildings, maps = data["buildings"], data["maps"]
    middle = [r for r in buildings if r["mechanism"] == "remote" and r["loops"] in (0.25, 0.5)]
    ten = [r for r in data["learned"] if r["observations"] == 10]
    names = np.array([r["map"] for r in maps])
    tests = {
        "H1": paired(column(middle, "history_r") - column(middle, "memoryless_r")),
        "H2": paired(column(middle, "memoryless_r") - column(middle, "shortest_r")),
        "H3": paired(column(maps, "history_r") - column(maps, "memoryless_r"), names),
        "H4": paired(column(ten, "shortest_j") - column(ten, "memoryless_j")),
    }
    ordered, running = sorted(tests, key=lambda k: tests[k]["p"]), 0.0
    for rank, key in enumerate(ordered):
        running = max(running, min(1.0, (len(ordered) - rank) * tests[key]["p"]))
        smallest = PROTOCOL["primary_hypotheses"][key]["smallest_effect_of_interest"]
        mean = tests[key]["mean_difference"]
        shown = running < 0.05 and mean > 0.0
        verdict = "not shown" if not shown else "supported" if mean >= smallest else "supported, too small to matter"
        tests[key].update(p_holm=running, smallest_effect_of_interest=smallest, verdict=verdict)

    scored = buildings + maps + data["suite96"]
    regret = column(scored, "modular_j") - column(scored, "history_j")
    trees = [r for r in buildings if r["loops"] == 0.0]
    checks = {
        "tree_worlds": len(trees),
        "tree_worlds_with_regret": int(sum(r["modular_j"] - r["history_j"] > 1e-9 for r in trees)),
        "worlds": len(scored),
        "regret_above_certificate": int((regret > column(scored, "gap") + 1e-9).sum())
        + int((column(scored, "memoryless_j") + 1e-9 < column(scored, "history_j")).sum()),
        "bound_above_optimum": int((column(scored, "bound") > column(scored, "history_j") + 1e-9).sum()),
    }
    learned = {}
    for count in EXPERIMENTS["learned"]["observations_per_hazard"]:
        rows = [r for r in data["learned"] if r["observations"] == count]
        learned[str(count)] = {
            name: float((column(rows, f"{name}_j") - column(rows, "optimum_j")).mean())
            for name in ("shortest", "memoryless", "history")
        }
        for name, worse, better in (
            ("memoryless_beats_shortest", "shortest", "memoryless"),
            ("history_beats_memoryless", "memoryless", "history"),
            ("history_beats_shortest", "shortest", "history"),
        ):
            learned[str(count)][name] = paired(column(rows, f"{worse}_j") - column(rows, f"{better}_j"))
    scaling = {}
    for rooms in EXPERIMENTS["scaling"]["rooms"]:
        rows = [r for r in data["scaling"] if r["rooms"] == rooms]
        scaling[str(rooms)] = {"cells": rows[0]["cells"], "hazards": statistics.mean(r["hazards"] for r in rows)}
        for name in ("modular", "history", "history_blind"):
            solved = [r for r in rows if r[f"{name}_expanded"] is not None]
            scaling[str(rooms)][name] = {
                "solved": len(solved),
                "worlds": len(rows),
                "median_ms": statistics.median(r[f"{name}_ms"] for r in rows),
                "max_ms": max(r[f"{name}_ms"] for r in rows),
                "median_expanded": statistics.median(r[f"{name}_expanded"] for r in solved) if solved else None,
            }
    drawn = {}
    for name in ("shortest", "memoryless", "history"):
        total = sum(r["draws"] for r in data["drawn"])
        z = [
            (r[f"{name}_returned"] - r["draws"] * r[f"{name}_r"])
            / math.sqrt(r["draws"] * r[f"{name}_r"] * (1 - r[f"{name}_r"]))
            for r in data["drawn"]
            if 0.0 < r[f"{name}_r"] < 1.0
        ]
        drawn[name] = {
            "observed": sum(r[f"{name}_returned"] for r in data["drawn"]) / total,
            "computed": float(column(data["drawn"], f"{name}_r").mean()),
            "largest_abs_z": max(map(abs, z), default=0.0),
            "worlds_with_random_outcome": len(z),
        }
    suite = {}
    for weight in EXPERIMENTS["suite96"]["weights"]:
        suite[str(weight)] = cell_summary([r for r in data["suite96"] if r["weight"] == weight])
    return {
        "primary": {key: tests[key] for key in sorted(tests)},
        "checks": checks,
        "suite96": suite,
        "buildings": {
            f"{m}/{loops}": cell_summary([r for r in buildings if r["mechanism"] == m and r["loops"] == loops])
            for m in EXPERIMENTS["buildings"]["mechanisms"]
            for loops in EXPERIMENTS["buildings"]["loops"]
        },
        "maps": {n: cell_summary([r for r in maps if r["map"] == n]) for n in EXPERIMENTS["maps"]["names"]},
        "learned": learned,
        "scaling": scaling,
        "drawn_closures": drawn,
    }


def write_rows(path: Path, rows: list[dict]) -> None:
    text = io.StringIO()
    writer = csv.DictWriter(text, rows[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    path.write_bytes(gzip.compress(text.getvalue().encode(), 9, mtime=0))


def read_rows(path: Path) -> list[dict]:
    def value(text: str):
        try:
            return int(text)
        except ValueError:
            pass
        try:
            return float(text)
        except ValueError:
            return text or None

    with gzip.open(path, "rt", newline="") as stream:
        return [{key: value(text) for key, text in row.items()} for row in csv.DictReader(stream)]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--split", choices=("development", "final"), default="development")
    parser.add_argument("--scale", type=float, default=1.0, help="share of the worlds; below 1 is a trial run")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--analyse-only", action="store_true", help="recompute summary.json from the raw rows")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    if args.analyse_only:
        data = {path.name.split(".")[0]: read_rows(path) for path in sorted(args.out.glob("*.csv.gz"))}
        summary = json.loads((args.out / "summary.json").read_text())
        summary["results"] = analyse(data)
        (args.out / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
        return
    base = PROTOCOL["seeds"][args.split][0]

    def seeds(count: int) -> range:
        return range(base, base + max(2, round(count * args.scale)))

    spec = EXPERIMENTS
    middle = [(loops, seed) for loops in (0.25, 0.5) for seed in seeds(200)]
    data, started = {}, time.time()
    with Pool() as pool:
        data["suite96"] = [row for rows in pool.map(suite_job, range(96)) for row in rows]
        data["buildings"] = pool.map(
            building_job,
            [
                (m, loops, seed)
                for m in spec["buildings"]["mechanisms"]
                for loops in spec["buildings"]["loops"]
                for seed in seeds(spec["buildings"]["worlds_per_cell"])
            ],
            chunksize=20,
        )
        data["maps"] = pool.map(
            map_job, [(n, seed) for n in spec["maps"]["names"] for seed in seeds(spec["maps"]["worlds_per_map"])]
        )
        data["learned"] = [row for rows in pool.map(learned_job, middle) for row in rows]
        data["drawn"] = pool.map(drawn_job, [(loops, seed) for loops in (0.25, 0.5) for seed in seeds(100)])
    # Timing runs alone, so that parallel workers do not disturb it.
    data["scaling"] = [scaling_job((rooms, seed)) for rooms in spec["scaling"]["rooms"] for seed in seeds(30)]
    for name, rows in data.items():
        write_rows(args.out / f"{name}.csv.gz", rows)
    revision = subprocess.run(["git", "rev-parse", "HEAD"], cwd=HERE, capture_output=True, text=True).stdout.strip()
    summary = {
        "evidence_level": "simulation",
        "split": args.split,
        "scale": args.scale,
        "source_revision": revision,
        "protocol_sha256": hashlib.sha256((HERE / "protocol.yaml").read_bytes()).hexdigest(),
        "python": platform.python_version(),
        "numpy": np.__version__,
        "seconds": round(time.time() - started, 1),
        "results": analyse(data),
    }
    (args.out / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")


if __name__ == "__main__":
    main()
