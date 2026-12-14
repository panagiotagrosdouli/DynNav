"""Check artifact presence and SHA-256, never certify scientific or hardware claims."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

STAGES = ("recorded_dataset", "gazebo", "physical_robot")
REQUIRED = {
    "recorded_dataset": ("source_data", "split", "metrics", "ros_trace"),
    "gazebo": ("world", "robot_model", "rosbag", "metrics", "simulator_log"),
    "physical_robot": ("rosbag", "metrics", "operator_record", "robot_configuration"),
}


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def validate_plan(plan, repo):
    rows = plan["contributions"]
    if [r["id"] for r in rows] != [f"C{i:02}" for i in range(1, 27)]:
        raise ValueError("expected ordered C01-C26 exactly once")
    for field in ("namespace", "target_package", "output_topic"):
        if len({r[field] for r in rows}) != 26:
            raise ValueError("duplicate " + field)
    for row in rows:
        if not row["output_topic"].startswith(row["namespace"] + "/"):
            raise ValueError("output outside contribution namespace")
        for field in ("directory", "historical_ros_source", "historical_dataset_document"):
            value = row.get(field)
            if value and not (repo / value).exists():
                raise ValueError("missing registered path: " + value)
        if not row["input_topics"] or not row["primary_metrics"] or not row["dataset_target"]:
            raise ValueError("incomplete mission contract")
    return rows


def inspect_manifest(folder, contribution, stage):
    path = folder / "manifest.json"
    if not path.is_file():
        return {"status": "MISSING", "reason": "manifest absent"}
    try:
        m = json.loads(path.read_text())
        if m["contribution"] != contribution or m["stage"] != stage:
            raise ValueError("wrong contribution or stage")
        if not re.fullmatch(r"[a-f0-9]{40}", m["git_commit"]):
            raise ValueError("expected exact Git commit")
        for key in ("run_id", "executed_at", "command", "ros_distro", "platform"):
            if not isinstance(m[key], str) or not m[key].strip():
                raise ValueError("missing " + key)
        if stage == "recorded_dataset":
            for key in ("dataset_name", "source_uri", "license_or_access_terms", "split_policy"):
                if not isinstance(m[key], str) or not m[key].strip():
                    raise ValueError("missing " + key)
        elif stage == "physical_robot":
            if m.get("actuation_scope") not in ("passive", "supervised_motion"):
                raise ValueError("physical scope missing")
            if not isinstance(m.get("robot_id"), str) or not m["robot_id"].strip():
                raise ValueError("named physical robot required")
            if contribution == "C25" and m["actuation_scope"] != "passive":
                raise ValueError("C25 physical evidence restricted to passive clean capture")
        roles, paths = set(), set()
        for a in m["artifacts"]:
            relative = Path(a["path"])
            p = (folder / relative).resolve()
            if relative.is_absolute() or not p.is_relative_to(folder.resolve()):
                raise ValueError("artifact outside run directory")
            if p in paths or not p.is_file() or p.stat().st_size == 0:
                raise ValueError("duplicate or empty/missing artifact")
            if not re.fullmatch(r"[a-f0-9]{64}", a["sha256"]) or digest(p) != a["sha256"]:
                raise ValueError("artifact hash mismatch: " + str(relative))
            paths.add(p)
            roles.add(a["role"])
        missing = set(REQUIRED[stage]) - roles
        if missing:
            raise ValueError("missing roles: " + ", ".join(sorted(missing)))
        return {"status": "ARTIFACTS_CHECKED_REVIEW_REQUIRED", "run_id": m["run_id"]}
    except (OSError, ValueError, TypeError, KeyError) as exc:
        return {"status": "INVALID", "reason": str(exc)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path("."))
    parser.add_argument("--runs", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--require-artifacts", action="store_true")
    args = parser.parse_args()
    plan = json.loads((args.repo / "configs/contributions/ros2_realdata_commissioning.json").read_text())
    rows = validate_plan(plan, args.repo)
    report = {"scope": "artifact integrity only; no experiment, scientific or safety certification",
              "contributions": {r["id"]: {s: inspect_manifest(args.runs / r["id"] / s, r["id"], s)
                                         for s in STAGES} for r in rows}}
    counts = {}
    for stages in report["contributions"].values():
        for result in stages.values():
            status = result["status"]
            counts[status] = counts.get(status, 0) + 1
    report["counts"] = counts
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(counts))
    return int(args.require_artifacts and counts.get("ARTIFACTS_CHECKED_REVIEW_REQUIRED", 0) != 78)


if __name__ == "__main__":
    sys.exit(main())
