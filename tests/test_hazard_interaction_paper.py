"""The paper's numbers, the retained rows and the protocol must agree."""

import csv
import gzip
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PAPER = ROOT / "paper/hazard_interaction"
RESULTS = ROOT / "results/hazard_interaction"
STUDY = ROOT / "research_experiments/interaction"


def rows(name):
    with gzip.open(RESULTS / f"{name}.csv.gz", "rt", newline="") as stream:
        return list(csv.DictReader(stream))


def mean_gain(data, better, worse):
    return sum(float(r[better]) - float(r[worse]) for r in data) / len(data)


def test_generated_files_match_the_results():
    done = subprocess.run([sys.executable, str(PAPER / "make_assets.py"), "--check"], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr


def test_results_belong_to_the_committed_protocols():
    for name, folder in (("protocol.yaml", RESULTS), ("protocol_gazebo.yaml", RESULTS / "gazebo")):
        summary = json.loads((folder / "summary.json").read_text())
        assert summary["split"] == "final"
        assert summary["protocol_sha256"] == hashlib.sha256((STUDY / name).read_bytes()).hexdigest()


def test_primary_differences_follow_from_the_raw_rows():
    primary = json.loads((RESULTS / "summary.json").read_text())["results"]["primary"]
    middle = [r for r in rows("buildings") if r["mechanism"] == "remote" and r["loops"] in ("0.25", "0.5")]
    ten = [r for r in rows("learned") if r["observations"] == "10"]
    expected = {
        "H1": mean_gain(middle, "history_r", "memoryless_r"),
        "H2": mean_gain(middle, "memoryless_r", "shortest_r"),
        "H3": mean_gain(rows("maps"), "history_r", "memoryless_r"),
        "H4": mean_gain(ten, "shortest_j", "memoryless_j"),
    }
    for key, value in expected.items():
        assert primary[key]["mean_difference"] == pytest.approx(value)


def test_gazebo_summary_counts_the_kept_episodes():
    folder = RESULTS / "gazebo"
    summary = json.loads((folder / "summary.json").read_text())
    episodes = [json.loads(line) for line in (folder / "episodes.jsonl").read_text().splitlines()]
    assert len(episodes) == summary["episodes"] == 300
    assert sum(e["returned"] == e["model_says_return"] for e in episodes) == summary["model_and_physics_agree"]


def test_manuscript_uses_only_known_numbers_and_references():
    text = (PAPER / "main.tex").read_text()
    known = set(json.loads((PAPER / "generated/provenance.json").read_text()))
    prefixes = ("HOne", "HTwo", "HThree", "HFour", "Suite", "Peak", "Building", "Map", "Learn", "Scale", "Drawn", "Gz", "Modular", "Cautious")
    used = {name for name in re.findall(r"\\([A-Z]\w+)", text) if name.startswith(prefixes)}
    assert used and used <= known
    keys = set(re.findall(r"@\w+\{([^,]+),", (PAPER / "references.bib").read_text()))
    cited = {key for group in re.findall(r"\\cite\{([^}]+)\}", text) for key in group.split(",")}
    assert cited == keys
