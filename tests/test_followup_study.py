"""The retained follow-up results belong to the registered protocol and the published text."""

import csv
import hashlib
import json
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results/followup_c04_c22_c24"


def test_results_match_protocol_and_trials():
    protocol = ROOT / "research_experiments/followup/protocol.yaml"
    summary = json.loads((RESULTS / "summary.json").read_text())
    assert summary["split"] == "final"
    assert summary["protocol_sha256"] == hashlib.sha256(protocol.read_bytes()).hexdigest()
    with (RESULTS / "trials.csv").open() as handle:
        trials = list(csv.DictReader(handle))
    for cid, plan in yaml.safe_load(protocol.read_text())["contributions"].items():
        rows, result = [t for t in trials if t["contribution"] == cid], summary["results"][cid]
        assert len(rows) == plan["units"] == result["n"]
        gap = np.mean([float(t["treatment"]) - float(t["baseline"]) for t in rows])
        assert np.isclose(gap, result["difference"])
        if abs(gap) < plan["useful"]:
            assert result["verdict"] != "supported"
