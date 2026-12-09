"""Only regression fixtures; never used as C02 research observations."""
import importlib.util
from pathlib import Path

import numpy as np
import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "experiments" / "eval_real_dingo_intervals.py"
SPEC = importlib.util.spec_from_file_location("c02_real_intervals", SCRIPT)
module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(module)


def test_later_test_residuals_do_not_change_alignment_or_radii():
    t = np.linspace(0, 4, 200)
    x = np.column_stack((t, np.sin(t)))
    y = x + np.array([4.0, -2.0])
    y[80:140, 0] += .2
    a = module.evaluate_pairs(x, y)
    y[140:, 0] += 10.0
    b = module.evaluate_pairs(x, y)
    assert a["split_indices"] == {"fit": [0, 80], "calibration": [80, 140], "test": [140, 200]}
    assert a["rotation"] == b["rotation"]
    assert a["translation_m"] == b["translation_m"]
    for nominal, methods in a["methods"].items():
        for name, result in methods.items():
            assert result["radius_m"] == b["methods"][nominal][name]["radius_m"]
            assert b["methods"][nominal][name]["covered"] == 0


def test_reject_invalid_or_insufficient_data():
    with pytest.raises(ValueError):
        module.evaluate_pairs(np.zeros((10, 2)), np.zeros((10, 2)))
    with pytest.raises(ValueError):
        module.evaluate_pairs(np.full((200, 2), np.nan), np.zeros((200, 2)))


def test_wrong_ground_truth_fails_without_fallback(tmp_path):
    fake = tmp_path / "fake.txt"
    fake.write_text("not the official source")
    with pytest.raises(ValueError, match="frozen official"):
        module.evaluate(tmp_path / "missing.bag", fake)
