"""Read the kept measurements of each contribution for the dashboard.

Every function returns an empty result when the files are absent, for example
in an installation without the repository. Nothing here computes a new number
except the counts of finished drives.
"""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STUDY = "results/replicated_c01_c26/RESULTS.md"
DRIVES = "results/closed_loop/RESULTS.md"
TRAINING = "contributions/21_ppo_navigation_agent/results/trained_policy"
FOLLOWUP = "results/followup_c04_c22_c24/trials.csv"


@dataclass(frozen=True)
class Measurement:
    """One row of a kept result table, with the page that it comes from."""

    study: str
    question: str
    alternative: str
    method_value: str
    alternative_value: str
    verdict: str
    source: str


def _rows(path: Path, contribution_id: str) -> list[list[str]]:
    if not path.is_file():
        return []
    lines = path.read_text(encoding="utf-8").splitlines()
    cells = ([cell.strip() for cell in line.strip().strip("|").split("|")] for line in lines if line.startswith("|"))
    return [row for row in cells if row[0] == contribution_id]


def measurements(contribution_id: str, root: Path = ROOT) -> list[Measurement]:
    """The kept comparisons of one contribution against its alternative."""
    found = []
    for row in _rows(root / STUDY, contribution_id):
        if len(row) >= 10:
            found.append(Measurement("Study in simulation", row[1], row[2], row[4], row[5], row[9].strip("*"), STUDY))
    for row in _rows(root / DRIVES, contribution_id):
        if len(row) >= 8:
            found.append(Measurement("Drives in Gazebo", row[3], row[2], row[4], row[5], row[7], DRIVES))
    return found


def ppo_training(root: Path = ROOT) -> tuple[list[dict[str, float]], dict[str, dict[str, float]]]:
    """Training curve and evaluation of the C21 policies, as kept after training."""
    curve, summary = root / TRAINING / "training_curve.csv", root / TRAINING / "summary.json"
    if not curve.is_file() or not summary.is_file():
        return [], {}
    with curve.open(newline="", encoding="utf-8") as stream:
        rows = [{key: float(value) for key, value in row.items()} for row in csv.DictReader(stream)]
    return rows, json.loads(summary.read_text(encoding="utf-8"))["policies"]


def curriculum_runs(root: Path = ROOT) -> list[dict[str, float]]:
    """The 40 paired trainings of C22: steps to the goal and success on the hardest stage."""
    path = root / FOLLOWUP
    if not path.is_file():
        return []
    runs = []
    with path.open(newline="", encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            if row["contribution"] == "C22":
                more = json.loads(row["secondary"])
                runs.append(
                    {
                        "seed": float(row["unit"]),
                        "curriculum_steps": float(row["treatment"]),
                        "flat_steps": float(row["baseline"]),
                        "curriculum_success": float(more["success"]),
                        "flat_success": float(more["success_baseline"]),
                    }
                )
    return runs
