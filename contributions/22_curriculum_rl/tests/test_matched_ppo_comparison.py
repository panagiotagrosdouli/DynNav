from __future__ import annotations

import importlib.util
from pathlib import Path
import sys

import pytest

pytest.importorskip("torch")
path = Path(__file__).resolve().parents[1] / "experiments" / "compare_actual_ppo.py"
spec = importlib.util.spec_from_file_location("c22_matched_ppo", path)
module = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = module
assert spec.loader is not None
spec.loader.exec_module(module)


def test_actual_comparison_matches_steps_and_uses_independent_evaluation_seeds(tmp_path):
    summary = module.run_comparison(
        step_budget=64,
        training_seeds=[25],
        eval_seeds=[1000, 1001],
        output=tmp_path,
    )

    assert len(summary["runs"]) == 2
    assert {row["environment_steps"] for row in summary["runs"]} == {64}
    assert {row["evaluation_trials"] for row in summary["runs"]} == {2}
    assert all(row["checkpoint_sha256"] for row in summary["runs"])
    assert all(row["training_log_sha256"] for row in summary["runs"])
    assert (tmp_path / "training.csv").exists()
    assert (tmp_path / "heldout.csv").exists()
    assert (tmp_path / "summary.json").exists()


def test_actual_comparison_rejects_overlapping_training_and_evaluation_seeds(tmp_path):
    with pytest.raises(ValueError, match="disjoint"):
        module.run_comparison(
            step_budget=64,
            training_seeds=[25],
            eval_seeds=[25, 1001],
            output=tmp_path,
        )
