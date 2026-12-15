import json

import pytest

from dynnav_dashboard.recorded_programme import load_recorded_programme


def test_recorded_programme_preserves_all_tracks_and_report_paths():
    data = load_recorded_programme()
    assert [row["id"] for row in data["tracks"]] == [f"C{i:02d}" for i in range(28)]
    assert all(row["remaining_gate"] for row in data["tracks"])


def test_recorded_programme_rejects_path_escape(tmp_path):
    data = load_recorded_programme()
    data["tracks"][0]["retained_report"] = "../outside.json"
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="unsafe report path"):
        load_recorded_programme(manifest)
