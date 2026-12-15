"""All-track replay request coverage, not execution evidence."""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def test_all_tracks_have_existing_triggered_workflows():
    config=json.loads((ROOT/"configs/contributions/full_recorded_validation.json").read_text())
    rows=config["expected_tracks"]
    assert [r["id"] for r in rows]==[f"C{i:02}" for i in range(28)]
    assert config["physical_dynnav_trials"]==0
    workflows={r["workflow"] for r in rows}
    assert len(workflows)==config["expected_distinct_workflows"]==21
    for row in rows:
        assert row["status"]=="requested_not_verified"
    for path in workflows:
        assert "configs/contributions/full_recorded_validation.json" in (ROOT/path).read_text()
