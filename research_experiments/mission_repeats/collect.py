"""Turn the finished repetition runs into jobs.csv and RESULTS.md.

    python collect.py --runs RUN_ID ... --out results/mission_repeats      # needs the gh command
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
import subprocess
from pathlib import Path

REPOSITORY = "panagiotagrosdouli/DynNav"
MISSION_STEP = "Start dedicated robot, audit measured sensors, and run scoped missions"


def gh(path: str) -> dict:
    return json.loads(subprocess.run(["gh", "api", path], check=True, capture_output=True, text=True).stdout)


def wilson(count: int, total: int) -> tuple[float, float]:
    z = 1.959963984540054
    centre = (count + z * z / 2) / (total + z * z)
    half = z * math.sqrt(count * (total - count) / total + z * z / 4) / (total + z * z)
    return centre - half, min(1.0, centre + half)


def table(rows: list[dict]) -> str:
    total = len(rows)
    good = sum(row["conclusion"] == "success" for row in rows)
    runs = sorted({row["run"] for row in rows})
    low, high = wilson(good, total)
    lines = [
        "# Repeated robot missions",
        "",
        f"{len(runs)} repetitions of every robot's own mission, each on a fresh machine and simulator. Gazebo only, "
        "no physical robot. [Protocol](../../research_experiments/mission_repeats/protocol.yaml), "
        "committed before the first run.",
        "",
        f"**{good} of {total} missions finished** (95% interval {100 * low:.1f}% to {100 * high:.1f}%).",
        "",
        "| Robot | Finished | 95% interval | Failed in |",
        "|---|---:|---:|---|",
    ]
    for robot in sorted({row["robot"] for row in rows}):
        mine = [row for row in rows if row["robot"] == robot]
        count = sum(row["conclusion"] == "success" for row in mine)
        low, high = wilson(count, len(mine))
        failed = sorted({row["failed_step"] for row in mine if row["failed_step"]})
        interval = f"{100 * low:.0f}–{100 * high:.0f}%"
        lines.append(f"| {robot} | {count}/{len(mine)} | {interval} | {'; '.join(failed) or '–'} |")
    lines += [
        "",
        "Each mission has one fixed scene, so this measures how reliably the system runs, not how well a method works "
        "in new places. Missions differ between robots; do not compare their rates.",
        "",
        "Runs: " + ", ".join(f"[{run}](https://github.com/{REPOSITORY}/actions/runs/{run})" for run in runs),
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--runs", nargs="+", type=int, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    rows, commits = [], set()
    for run in args.runs:
        info = gh(f"repos/{REPOSITORY}/actions/runs/{run}")
        if info["status"] != "completed":
            raise SystemExit(f"run {run} has not finished")
        commits.add(info["head_sha"])
        for job in gh(f"repos/{REPOSITORY}/actions/runs/{run}/jobs?per_page=100&filter=all")["jobs"]:
            match = re.fullmatch(r"simulation \((C\d\d), (\w+)\)", job["name"])
            if match:
                robot = match[1] + (" (fixed target)" if match[2] == "fixed_target" else "")
                failed = next((s["name"] for s in job["steps"] if s["conclusion"] == "failure"), "")
                rows.append(
                    {
                        "run": run,
                        "attempt": job["run_attempt"],
                        "job": job["id"],
                        "robot": robot,
                        "conclusion": job["conclusion"],
                        "failed_step": "mission" if failed == MISSION_STEP else failed,
                    }
                )
    if len(commits) != 1:
        raise SystemExit(f"the runs use different commits: {commits}")
    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out / "jobs.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    (args.out / "RESULTS.md").write_text(table(rows))
    print(table(rows))


if __name__ == "__main__":
    main()
