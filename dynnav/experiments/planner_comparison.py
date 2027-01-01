"""Compare the planners of this package on the same synthetic grids with hazards.

    python -m dynnav.experiments.planner_comparison --smoke
    python -m dynnav.experiments.planner_comparison

A planner returns a route; the route is then scored with one exact model:
independent closures, and ``R`` the probability of reaching the start from the
goal after the closures that the route activated. Half of the hazards sit on a
shortest route on purpose, so the numbers show how the planners differ when
hazards matter. They do not show how often that happens, and they are not a
robot experiment.
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import statistics
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from dynnav import provenance
from dynnav.commitment_hazard import (
    CommitmentClosure,
    CommitmentHazardModel,
    exact_history_conditioned_return_probability,
)
from dynnav.planners.astar import astar
from dynnav.planners.belief_commitment_astar import BeliefCommitmentAStarConfig, belief_commitment_astar
from dynnav.planners.commitment_aware_astar import commitment_aware_astar
from dynnav.planners.commitment_cut_astar import commitment_cut_astar
from dynnav.planners.commitment_safe_return_astar import SafeReturnConstraintConfig, commitment_safe_return_astar
from dynnav.planners.compressed_commitment_astar import compressed_commitment_astar
from dynnav.planners.grid_map import GridCell, GridMap
from dynnav.planners.recoverability_astar import PlannerMode, recoverability_astar
from dynnav.planners.robust_commitment_astar import robust_commitment_astar

WEIGHT = 4.0
SAFE_RETURN = 0.8
MAX_DRAWS = 10_000
Planner = Callable[[GridMap, GridCell, GridCell, CommitmentHazardModel], object]


@dataclass(frozen=True)
class ComparisonConfig:
    """Size of the comparison; every scene follows from ``seed``."""

    seed: int = 0
    scenes: int = 60
    size: int = 10
    density: float = 0.22
    hazards: int = 5

    def __post_init__(self) -> None:
        if min(self.scenes, self.hazards) < 1 or self.size < 4 or self.seed < 0:
            raise ValueError("scenes and hazards must be positive, size at least 4 and seed nonnegative")
        if not 0 <= self.density < 0.5:
            raise ValueError("density must be in [0, 0.5)")
        if self.hazards > 12:
            raise ValueError("the exact score supports at most 12 hazards")
        if 2 * self.size - 1 < self.hazards + 3:
            raise ValueError("the grid is too small for this many hazards on a route")


PLANNERS: dict[str, Planner] = {
    "A*": lambda g, s, t, m: astar(g, s, t),
    "Risk-aware A*": lambda g, s, t, m: recoverability_astar(
        g.__class__.from_obstacles(g.width, g.height, g.obstacles, risk=_closure_risk(m)),
        s,
        t,
        mode=PlannerMode.RISK_AWARE,
    ),
    "History-aware": lambda g, s, t, m: commitment_aware_astar(g, s, t, safe_cells={s}, hazard_model=m),
    "Compressed history": lambda g, s, t, m: compressed_commitment_astar(g, s, t, safe_cells={s}, hazard_model=m),
    "Return cut (approximate)": lambda g, s, t, m: commitment_cut_astar(g, s, t, safe_cells={s}, hazard_model=m),
    "Robust (worst dependence)": lambda g, s, t, m: robust_commitment_astar(g, s, t, safe_cells={s}, hazard_model=m),
    "Belief (arming 0.7)": lambda g, s, t, m: belief_commitment_astar(
        g,
        s,
        t,
        safe_cells={s},
        hazard_model=m,
        arming_probabilities=(0.7,) * len(m.closures),
        config=BeliefCommitmentAStarConfig(recoverability_weight=WEIGHT),
    ),
    f"Safe return >= {SAFE_RETURN}": lambda g, s, t, m: commitment_safe_return_astar(
        g,
        s,
        t,
        safe_cells={s},
        hazard_model=m,
        config=SafeReturnConstraintConfig(minimum_return_probability=SAFE_RETURN),
    ),
}


def _closure_risk(model: CommitmentHazardModel) -> dict[GridCell, float]:
    """What a planner without history can know: a cell that may close is risky."""
    return {closure.closure_cell: closure.closure_probability for closure in model.closures}


def make_scene(config: ComparisonConfig, number: int) -> tuple[GridMap, GridCell, GridCell, CommitmentHazardModel]:
    """Draw one connected grid; half of the triggers and closures lie on a shortest route."""
    rng = random.Random(f"{config.seed}:{number}")
    start, goal = (0, 0), (config.size - 1, config.size - 1)
    for _ in range(MAX_DRAWS):
        cells = [(x, y) for x in range(config.size) for y in range(config.size)]
        blocked = {c for c in cells if rng.random() < config.density} - {start, goal}
        grid = GridMap.from_obstacles(config.size, config.size, blocked)
        route = astar(grid, start, goal).path
        if len(route) < config.hazards + 3:
            continue
        free = [c for c in cells if c not in blocked and c not in (start, goal)]
        edges = [(a, b) for a in free for b in grid.neighbors4(a)]
        half = (config.hazards + 1) // 2
        triggers = rng.sample(list(zip(route, route[1:], strict=False)), half)
        shut = rng.sample(route[1:-1], half)
        others = [e for e in edges if e not in triggers]
        triggers += rng.sample(others, config.hazards - half)
        shut += rng.sample([c for c in free if c not in shut], config.hazards - half)
        closures = tuple(
            CommitmentClosure(edge, cell, rng.choice((0.3, 0.6, 0.9)))
            for edge, cell in zip(triggers, shut, strict=True)
        )
        return grid, start, goal, CommitmentHazardModel(closures)
    raise ValueError(f"no scene with a long enough route in {MAX_DRAWS} draws; use a lower density or fewer hazards")


def run(config: ComparisonConfig) -> list[dict[str, object]]:
    """Plan every scene with every planner and score each route with the exact model."""
    rows: list[dict[str, object]] = []
    for number in range(config.scenes):
        grid, start, goal, model = make_scene(config, number)
        shortest = len(astar(grid, start, goal).path) - 1
        for name, plan in PLANNERS.items():
            begin = time.perf_counter()
            result = plan(grid, start, goal, model)
            elapsed = (time.perf_counter() - begin) * 1000.0
            path = tuple(result.path)
            home = exact_history_conditioned_return_probability(grid, path, {start}, model) if result.success else None
            rows.append(
                {
                    "scene": number,
                    "planner": name,
                    "found": bool(result.success),
                    "steps": len(path) - 1 if path else None,
                    "extra_steps": len(path) - 1 - shortest if path else None,
                    "return_probability": home,
                    "expanded": result.nodes_expanded,
                    "milliseconds": round(elapsed, 3),
                }
            )
    return rows


def interval(values: Sequence[float], seed: int = 0, draws: int = 2000) -> tuple[float, float]:
    """95% bootstrap interval of the mean."""
    rng = random.Random(seed)
    means = sorted(statistics.fmean(rng.choices(values, k=len(values))) for _ in range(draws))
    return means[int(0.025 * draws)], means[int(0.975 * draws) - 1]


def summarize(rows: Sequence[dict[str, object]]) -> list[dict[str, object]]:
    """One line for each planner; the gain is paired with plain A* on the same scenes."""
    base = {r["scene"]: float(r["return_probability"]) for r in rows if r["planner"] == "A*"}
    table = []
    for name in dict.fromkeys(str(r["planner"]) for r in rows):
        mine = [r for r in rows if r["planner"] == name]
        found = [r for r in mine if r["found"]]
        gains = [float(r["return_probability"]) - base[r["scene"]] for r in found]
        table.append(
            {
                "planner": name,
                "scenes": len(mine),
                "no_route": len(mine) - len(found),
                "return_probability": (
                    statistics.fmean(float(r["return_probability"]) for r in found) if found else None
                ),
                "gain_over_astar": statistics.fmean(gains) if gains else None,
                "gain_interval_95": list(interval(gains)) if gains else None,
                "extra_steps": statistics.fmean(float(r["extra_steps"]) for r in found) if found else None,
                "median_expanded": statistics.median(int(r["expanded"]) for r in mine),
                "median_milliseconds": statistics.median(float(r["milliseconds"]) for r in mine),
            }
        )
    return table


def markdown(table: Sequence[dict[str, object]], config: ComparisonConfig) -> str:
    """Readable summary with its limits."""
    lines = [
        "# Planner comparison on synthetic grids",
        "",
        f"{config.scenes} random {config.size}×{config.size} grids, seed {config.seed}, {config.hazards} hazards each, "
        "half of them placed on a shortest route. Every route is scored by the same exact model.",
        "",
        "| Planner | Chance to return | Gain over A* (95% interval) | Extra steps | No route | Expanded | Time (ms) |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for row in table:
        if row["return_probability"] is None:
            lines.append(f"| {row['planner']} | – | – | – | {row['no_route']} | {row['median_expanded']:.0f} | – |")
            continue
        low, high = row["gain_interval_95"]
        gain = "–" if row["planner"] == "A*" else f"{row['gain_over_astar']:+.3f} ({low:+.3f} to {high:+.3f})"
        lines.append(
            f"| {row['planner']} | {row['return_probability']:.3f} | {gain} | {row['extra_steps']:.2f} | "
            f"{row['no_route']} | {row['median_expanded']:.0f} | {row['median_milliseconds']:.2f} |"
        )
    lines += [
        "",
        "Synthetic scenes only. A planner that refuses a route is averaged over the scenes where it found one. "
        "Times depend on the computer.",
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> None:
    """Command line."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--smoke", action="store_true", help="3 scenes")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--scenes", type=int, default=60)
    parser.add_argument("--out", type=Path, default=Path("results/benchmarks/planner_comparison"))
    parser.add_argument("--overwrite", action="store_true", help="allow replacing a result that git tracks")
    args = parser.parse_args(argv)
    config = ComparisonConfig(seed=args.seed, scenes=3 if args.smoke else args.scenes)
    provenance.protect(args.out / "summary.json", overwrite=args.overwrite)
    rows = run(config)
    table = summarize(rows)
    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out / "routes.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    (args.out / "summary.json").write_text(json.dumps(table, indent=2) + "\n", encoding="utf-8")
    (args.out / "RESULTS.md").write_text(markdown(table, config), encoding="utf-8")
    provenance.write(
        args.out / "provenance.json",
        provenance.collect(
            kind="synthetic", config=vars(config), seed=config.seed, trials=config.scenes, output=args.out
        ),
    )
    print(markdown(table, config))


if __name__ == "__main__":
    main()
