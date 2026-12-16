"""Publish the same historical recorded-data audit in both independent web roots."""
from __future__ import annotations

import argparse
import json
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "docs/audits/REAL_DATA_REPLAY_2026-12-15.json"
OUTPUTS = ("website/data/recorded-evidence.json", "vercel_app/data/recorded-evidence.json")


def validate(data: dict, root: Path) -> None:
    tracks = data["tracks"]
    if [row["id"] for row in tracks] != [f"C{i:02d}" for i in range(28)]:
        raise ValueError("Expected ordered C00-C27 records")
    if not isinstance(data["date"], str) or not data["date"] or not data["scope"]:
        raise ValueError("Missing historical audit context")
    for row in tracks:
        for key in ("dataset", "scope", "execution", "remaining_gate", "retained_report"):
            if not isinstance(row[key], str) or not row[key].strip():
                raise ValueError(f"{row['id']}: missing {key}")
        if type(row["run_id"]) is not int or row["run_id"] <= 0:
            raise ValueError("Invalid run ID")
        if type(row["full_real_world_validation"]) is not bool:
            raise ValueError("Invalid validation boundary")
        if type(row["physical_dynnav_trials"]) is not int or row["physical_dynnav_trials"] < 0:
            raise ValueError("Invalid physical trial count")
        path = PurePosixPath(row["retained_report"])
        target = (root / path).resolve()
        if path.is_absolute() or ".." in path.parts or "\\" in str(path):
            raise ValueError("Unsafe evidence path")
        if not target.is_relative_to(root.resolve()) or not target.is_file():
            raise ValueError(f"Missing evidence file: {path}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    raw = (ROOT / SOURCE).read_bytes()
    validate(json.loads(raw), ROOT)
    for output in OUTPUTS:
        path = ROOT / output
        if args.check:
            if not path.is_file() or path.read_bytes() != raw:
                raise SystemExit(f"Out-of-date evidence catalogue: {output}")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
    print("Validated C00-C27 historical evidence catalogue in both web roots.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
