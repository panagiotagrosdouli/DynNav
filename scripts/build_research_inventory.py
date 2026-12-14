#!/usr/bin/env python3
"""Build a conservative, machine-readable C01–C26 research inventory.

File existence is implementation discovery, never evidence that an algorithm works.
"""
from __future__ import annotations

import argparse
import json
from hashlib import sha256
from pathlib import Path

import yaml


def build_inventory(root: Path) -> dict:
    registry_path = root / "configs/contributions/registry.yaml"
    suite_path = root / "configs/contributions/experiments.yaml"
    matrix_path = root / "configs/contributions/real_validation_matrix.yaml"
    registry = yaml.safe_load(registry_path.read_text(encoding="utf-8"))
    suite = yaml.safe_load(suite_path.read_text(encoding="utf-8"))
    matrix = yaml.safe_load(matrix_path.read_text(encoding="utf-8"))
    entries = registry["contributions"]
    experiments = suite["experiments"]
    real_validation = matrix["next_real_validation"]
    expected = {f"C{i:02d}" for i in range(1, 27)}
    ids = [entry["id"] for entry in entries]
    experiment_ids = [experiment["contribution_id"] for experiment in experiments]
    if len(ids) != 26 or set(ids) != expected or len(set(ids)) != 26:
        raise ValueError("canonical registry must contain exactly C01–C26 once")
    if len(experiment_ids) != 26 or set(experiment_ids) != expected or len(set(experiment_ids)) != 26:
        raise ValueError("canonical experiment suite must contain exactly one experiment per C01–C26")
    validation_ids = [item["id"] for item in real_validation]
    if len(validation_ids) != 26 or set(validation_ids) != expected or len(set(validation_ids)) != 26:
        raise ValueError("real validation matrix must contain exactly one action per C01–C26")
    by_id = {experiment["contribution_id"]: experiment for experiment in experiments}
    real_validation_by_id = {item["id"]: item for item in real_validation}
    records = []
    for entry in entries:
        cid = entry["id"]
        exp = by_id[cid]
        directory = root / entry["directory"]
        if not directory.is_dir():
            raise ValueError(f"{cid}: missing contribution directory")
        source_files = sorted(
            p.relative_to(root).as_posix()
            for p in directory.rglob("*.py")
            if "__pycache__" not in p.parts
        )
        test_files = [p for p in source_files if "/test" in p or p.startswith("tests/")]
        runner = exp["runner"]
        if not (root / runner).is_file():
            raise ValueError(f"{cid}: missing registered runner {runner}")
        records.append({
            "id": cid,
            "title": entry["title"],
            "registered_status": entry["status"],
            "directory": entry["directory"],
            "source_files": source_files,
            "test_files": test_files,
            "runner": runner,
            "experiment_id": exp["experiment_id"],
            "smoke_arguments": exp["smoke_arguments"],
            "output_argument": exp["output_argument"],
            "artifact": exp["artifact"],
            "next_real_validation": real_validation_by_id[cid]["action"],
            "required_real_data_or_environment": real_validation_by_id[cid]["required_data"],
            "declared_evidence_level": exp["evidence_level"],
            "hypothesis": exp["hypothesis"],
            "baselines": exp["baselines"],
            "metrics": exp["primary_metrics"],
            "optional_dependencies": exp["optional_dependencies"],
            "declared_limitation": exp["limitation"],
            "evidence_verified_by_this_audit": False,
            "real_data_verified_by_this_audit": False,
            "physical_robot_verified_by_this_audit": False,
            "next_validation": "Execute the registered synthetic smoke, then complete the contribution-specific real validation action above.",
        })
    return {
        "schema_version": 1,
        "source_sha256": {
            "configs/contributions/registry.yaml": sha256(registry_path.read_bytes()).hexdigest(),
            "configs/contributions/experiments.yaml": sha256(suite_path.read_bytes()).hexdigest(),
            "configs/contributions/real_validation_matrix.yaml": sha256(matrix_path.read_bytes()).hexdigest(),
        },
        "source_of_truth": [
            "configs/contributions/registry.yaml",
            "configs/contributions/experiments.yaml",
            "configs/contributions/real_validation_matrix.yaml",
        ],
        "scope": "Executable synthetic smoke definitions and contribution-specific next real-validation gates; no experiments executed by this report",
        "contribution_count": len(records),
        "theory_track": {"id": "C27", "registered_executable": False},
        "limitations": [
            "Declared evidence levels are not independently verified.",
            "Presence of source, runner or tests does not establish functional correctness.",
            "Dataset hashes, ROS 2 integration, physical execution and scientific findings are not checked.",
        ],
        "contributions": records,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = build_inventory(args.root.resolve())
    payload = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload, encoding="utf-8")
    else:
        print(payload, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
