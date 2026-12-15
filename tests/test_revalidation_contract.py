"""Synthetic mutation controls and complete repository join."""
import json
from pathlib import Path

import pytest

from dynnav_dashboard.revalidation import (
    EXPECTED, GATE, LEDGER, REQUEST, SNAPSHOT, load_revalidation, read_json,
)

ROOT = Path(__file__).resolve().parents[1]


def fixture_root(tmp_path):
    for name in (GATE, LEDGER, REQUEST, SNAPSHOT):
        target = tmp_path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((ROOT / name).read_bytes())
    for row in json.loads((ROOT / LEDGER).read_text())["tracks"]:
        name = row["retained_report"]
        target = tmp_path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(b"{}")
    return tmp_path


def mutate(root, path, fn):
    obj = json.loads((root / path).read_text())
    fn(obj)
    (root / path).write_text(json.dumps(obj))


def test_full_join():
    result = load_revalidation(ROOT, verify_workflow_files=True)
    assert [r["id"] for r in result["tracks"]] == EXPECTED
    assert result["workflow_count"] == 21
    assert len({r["rerun_id"] for r in result["tracks"]}) == 21
    assert all(not r["full_real_world_validation"] for r in result["tracks"])
    assert result["tracks"][8]["rerun_id"] == result["tracks"][25]["rerun_id"]
    assert all(len(r["retained_report_sha256"]) == 64 for r in result["tracks"])


@pytest.mark.parametrize("kind", ["missing", "duplicate", "wrong_request", "status"])
def test_snapshot_mismatch(tmp_path, kind):
    root = fixture_root(tmp_path)

    def change(obj):
        if kind == "missing":
            obj["runs"].pop()
        elif kind == "duplicate":
            obj["runs"][1]["run_id"] = obj["runs"][0]["run_id"]
        elif kind == "wrong_request":
            obj["request"] = "unrelated"
        else:
            obj["runs"][0]["conclusion"] = "success"

    mutate(root, SNAPSHOT, change)
    with pytest.raises(ValueError):
        load_revalidation(root)


def test_wrong_report(tmp_path):
    root = fixture_root(tmp_path)
    mutate(root, GATE, lambda obj: obj["tracks"][0].update(retained_report="wrong.json"))
    with pytest.raises(ValueError, match="conflicting"):
        load_revalidation(root)


def test_duplicate_json_key(tmp_path):
    p = tmp_path / "duplicate.json"
    p.write_text('{"id": 0, "id": 1}')
    with pytest.raises(ValueError, match="duplicate JSON key"):
        read_json(p)
