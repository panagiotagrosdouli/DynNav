"""Combine round trips into trips.jsonl and summary.json."""

import argparse
import json
import math
from pathlib import Path


def wilson(count: int, total: int) -> list[float]:
    z = 1.959963984540054
    centre = (count + z * z / 2) / (total + z * z)
    half = z * math.sqrt(count * (total - count) / total + z * z / 4) / (total + z * z)
    return [round(centre - half, 4), round(centre + half, 4)]


def mean(values):
    values = [v for v in values if v is not None]
    return round(sum(values) / len(values), 2) if values else None


def summarize(rows: list[dict]) -> dict:
    result = {}
    for mode in sorted({row["mode"] for row in rows}):
        mine = [row for row in rows if row["mode"] == mode]
        back = sum(bool(row.get("returned")) for row in mine)
        result[mode] = {
            "trips": len(mine),
            "setup_failures": sum("setup" in row for row in mine),
            "reached_goal": sum(row.get("out", {}).get("outcome") == "reached" for row in mine),
            "returned": back,
            "returned_ci95": wilson(back, len(mine)),
            "both_ways_home_shut": sum(len(row.get("shut", [])) == 2 for row in mine),
            "mean_seconds_out": mean([row.get("out", {}).get("sim_seconds") for row in mine]),
            "mean_seconds_back_when_returned": mean(
                [row["back"]["sim_seconds"] for row in mine if row.get("returned")]
            ),
        }
    return {"evidence_level": "Gazebo and Nav2, one building of our own, no physical robot", "planners": result}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trips", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    rows = [json.loads(path.read_text()) for path in sorted(args.trips.glob("*_*.json"))]
    rows.sort(key=lambda row: (row["seed"], row["mode"]))
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "trips.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    (args.out / "summary.json").write_text(json.dumps(summarize(rows), indent=1) + "\n")
    print(json.dumps(summarize(rows), indent=1))


if __name__ == "__main__":
    main()
