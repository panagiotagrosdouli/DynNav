"""Pinned real-world LILocBench measurement reader; no experiment is run here."""

from __future__ import annotations

import json
from pathlib import Path

EVIDENCE = Path(__file__).resolve().parents[2] / "app/data/lilocbench_real_map_validation.json"


def load_lilocbench_evidence(path: Path = EVIDENCE) -> dict:
    """Read and check the kept LILocBench evidence."""
    payload = json.loads(path.read_text(encoding="utf-8"))
    required = (
        "dataset",
        "sequence",
        "evidence_class",
        "workflow_run_id",
        "pose_count",
        "outside_map_samples",
        "blocked_or_unknown_samples",
        "same_cell_samples",
        "adjacent_cell_transitions",
        "skipped_cell_intervals",
        "map_yaml_sha256",
        "map_image_sha256",
        "poses_sha256",
    )
    missing = [key for key in required if key not in payload]
    if missing:
        raise ValueError("Real-data evidence missing: " + ", ".join(missing))
    if payload["evidence_class"] != "observational_real_trajectory_map_alignment":
        raise ValueError("Unexpected evidence class")
    samples = payload["pose_count"]
    intervals = sum(
        payload[key] for key in ("same_cell_samples", "adjacent_cell_transitions", "skipped_cell_intervals")
    )
    if samples < 2 or intervals != samples - 1:
        raise ValueError("Observed transition counts do not reconcile")
    for key in ("map_yaml_sha256", "map_image_sha256", "poses_sha256"):
        value = payload[key]
        if not isinstance(value, str) or len(value) != 64 or any(digit not in "0123456789abcdef" for digit in value):
            raise ValueError(f"Invalid provenance hash: {key}")
    return payload
