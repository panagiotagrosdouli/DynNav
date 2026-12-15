"""Read the pinned C00–C27 real-data replay audit without promoting claims."""

from __future__ import annotations

import json
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "docs/audits/REAL_DATA_REPLAY_2026-12-15.json"
REPOSITORY = "https://github.com/panagiotagrosdouli/DynNav"


def load_recorded_programme(path: Path = MANIFEST, *, root: Path = ROOT) -> dict:
    """Validate identities, evidence paths and scope; never execute a replay."""
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("tracks"), list):
        raise ValueError("Invalid recorded programme manifest")
    rows = data["tracks"]
    expected = [f"C{i:02d}" for i in range(28)]
    if not all(isinstance(row, dict) for row in rows) or [row.get("id") for row in rows] != expected:
        raise ValueError("Expected ordered C00–C27 evidence records")
    if not isinstance(data.get("scope"), str) or not isinstance(data.get("date"), str):
        raise ValueError("Missing audit scope or date")
    for row in rows:
        for key in ("dataset", "scope", "remaining_gate", "retained_report", "execution"):
            if not isinstance(row.get(key), str) or not row[key]:
                raise ValueError(f"{row['id']}: missing {key}")
        if type(row.get("run_id")) is not int or row["run_id"] <= 0:
            raise ValueError(f"{row['id']}: invalid workflow run ID")
        report = PurePosixPath(row["retained_report"])
        if report.is_absolute() or ".." in report.parts or "\\" in str(report):
            raise ValueError(f"{row['id']}: unsafe report path")
        target = (root / report).resolve()
        if not target.is_relative_to(root.resolve()) or not target.is_file():
            raise ValueError(f"{row['id']}: missing or unsafe retained report")
        if type(row.get("full_real_world_validation")) is not bool:
            raise ValueError(f"{row['id']}: missing validation boundary")
        if type(row.get("physical_dynnav_trials")) is not int or row["physical_dynnav_trials"] < 0:
            raise ValueError(f"{row['id']}: invalid physical trial count")
    return data
