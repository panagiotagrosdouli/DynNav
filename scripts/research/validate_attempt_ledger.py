"""Validate pilot attempt records without inferring missing outcomes."""
import argparse
import json
import math
from pathlib import Path

REQUIRED = (
    "scenario", "pair_id", "policy", "seed", "attempt_id", "retry_of",
    "source_sha", "environment_digest", "map_id", "config_digest",
    "startup_status", "mission_status", "termination_reason", "elapsed_s",
    "raw_log_path",
)
TEXT = set(REQUIRED) - {"seed", "retry_of", "elapsed_s"}
METRICS = ("path_length_m", "final_goal_error_m", "predicted_safe_set_connectivity")


def nonnegative(value):
    return type(value) in (int, float) and math.isfinite(value) and value >= 0


def validate(records):
    errors = []
    seen = {}
    for line, row in enumerate(records, 1):
        def error(message):
            errors.append(f"record {line}: {message}")
        if not isinstance(row, dict):
            error("expected object")
            continue
        for key in REQUIRED:
            if key not in row:
                error(f"missing {key}")
        for key in sorted(TEXT):
            if not isinstance(row.get(key), str) or not row[key].strip():
                error(f"invalid {key}")
        if type(row.get("seed")) is not int:
            error("seed must be an integer")
        if not nonnegative(row.get("elapsed_s")):
            error("invalid elapsed_s")
        for key in METRICS:
            value = row.get(key)
            if value is not None and (not nonnegative(value) or
                    (key == "predicted_safe_set_connectivity" and value > 1)):
                error(f"invalid {key}")
        value = row.get("physical_return_completed")
        if value is not None and type(value) is not bool:
            error("physical_return_completed must be boolean or null")
        aid = row.get("attempt_id")
        if not isinstance(aid, str) or not aid.strip():
            continue
        if aid in seen:
            error("duplicate attempt_id")
            continue
        parent = row.get("retry_of")
        if parent is not None:
            if not isinstance(parent, str) or parent not in seen:
                error("retry_of must reference an earlier attempt")
            else:
                for key in ("scenario", "pair_id", "policy", "seed", "source_sha",
                            "environment_digest", "map_id", "config_digest"):
                    if row.get(key) != seen[parent].get(key):
                        error(f"retry differs in {key}")
        seen[aid] = row
    if not seen:
        errors.append("ledger contains no attempts")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ledger", type=Path)
    args = parser.parse_args()
    try:
        records = [json.loads(line) for line in args.ledger.read_text(
            encoding="utf-8").splitlines() if line.strip()]
        errors = validate(records)
    except (OSError, ValueError, OverflowError) as exc:
        parser.exit(1, f"Invalid ledger: {exc}\n")
    for error in errors:
        print(error)
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
