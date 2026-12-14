"""Regression contracts for pinned real LILocBench website evidence."""

import json
from pathlib import Path

import pytest

from dynnav_dashboard.real_data_evidence import load_lilocbench_evidence


def test_measured_evidence_has_traceable_counts() -> None:
    data = load_lilocbench_evidence()
    assert data["dataset"] == "LILocBench"
    assert data["pose_count"] == 3194
    assert data["same_cell_samples"] + data["adjacent_cell_transitions"] + data["skipped_cell_intervals"] == 3193
    assert data["outside_map_samples"] == 0
    assert "DynNav planner execution" in data["not_evidence_of"]


def test_rejects_fabricated_interval_totals(tmp_path: Path) -> None:
    data = load_lilocbench_evidence()
    data["adjacent_cell_transitions"] += 1
    path = tmp_path / "bad.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="do not reconcile"):
        load_lilocbench_evidence(path)


def test_rejects_invalid_hash(tmp_path: Path) -> None:
    data = load_lilocbench_evidence()
    data["poses_sha256"] = "unknown"
    path = tmp_path / "bad.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="provenance hash"):
        load_lilocbench_evidence(path)
