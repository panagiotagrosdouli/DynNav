"""The closed-loop table and the robot pages must follow from the kept trials."""

import json
import runpy
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
yaml = pytest.importorskip("yaml")
report = runpy.run_path(str(ROOT / "scripts/closed_loop/report.py"))
PROTOCOL = yaml.safe_load((ROOT / "scripts/closed_loop/protocol.yaml").read_text())


def test_every_registered_trial_is_kept_once():
    rows = [json.loads(line) for line in report["TRIALS"].read_text().splitlines()]
    low, high = map(int, PROTOCOL["seeds"].split("-"))
    wanted = {(m, s, use) for m in PROTOCOL["missions"] for s in range(low, high + 1) for use in (True, False)}
    assert len(rows) == len(wanted)
    assert {(r["id"], r["seed"], r["with"]) for r in rows} == wanted
    assert list(report["MISSIONS"]) == list(PROTOCOL["missions"])


def test_table_and_robot_pages_are_up_to_date():
    table = report["analyse"]([json.loads(line) for line in report["TRIALS"].read_text().splitlines()])
    assert report["TRIALS"].with_name("RESULTS.md").read_text() == report["results"](table)
    for path, text in report["pages"](table).items():
        assert path.read_text() == text, path


def test_exact_test_and_correction():
    assert report["mcnemar"](0, 0) == 1.0
    assert report["mcnemar"](6, 0) == pytest.approx(2 / 64)
    assert report["mcnemar"](3, 3) == 1.0
    assert report["holm"]({"a": 0.01, "b": 0.03, "c": 0.02}) == pytest.approx({"a": 0.03, "c": 0.04, "b": 0.04})


def test_repeat_after_the_corrections_says_what_the_page_says():
    def done(path):
        return {(r["id"], r["seed"], r["with"]): r["done"] for r in map(json.loads, path.read_text().splitlines())}

    first, again = done(report["TRIALS"]), done(report["TRIALS"].with_name("repeat_2027-01-02.jsonl"))
    assert len(again) == 440
    assert {key[0] for key in again if again[key] != first[key]} == {"C23"}
    assert sum(again[key] for key in again if key[0] == "C23" and key[2]) == 18
