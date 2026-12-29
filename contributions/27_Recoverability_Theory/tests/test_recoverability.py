"""Tests for C27: Recoverability Theory — pytest wrapper around reference tests."""
import sys
import importlib.util
from pathlib import Path

import numpy as np
import pytest

# Load the reference research module
_ref_path = Path(__file__).resolve().parents[1] / "reference" / "research.py"
_spec = importlib.util.spec_from_file_location("c27_research", _ref_path)
_ref = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_ref)

evaluate = _ref.evaluate


def test_line_grid_passes():
    grid = np.full((3, 12), -1)
    grid[1, :] = 0  # single free row
    result = evaluate(grid)
    assert result["passed"] is True
    assert result["connected_cells"] == 12
    assert result["observed_free_cells"] == 12


def test_line_grid_exact_probability():
    grid = np.full((3, 12), -1)
    grid[1, :] = 0
    result = evaluate(grid)
    # Midpoint probability at p=0.5 should be ~0.125 (from reference test)
    assert pytest.approx(result["results"][0]["values"][2]["exact"], abs=1e-6) == 0.125


def test_free_room():
    grid = np.zeros((12, 12), dtype=int)
    result = evaluate(grid)
    assert result["passed"] is True
    # Prob of return from adjacent cell at p=1.0 is 0 (no obstacle = never blocked)
    assert result["results"][1]["values"][-1]["exact"] == pytest.approx(0.0)


def test_invalid_grid_raises():
    with pytest.raises(ValueError):
        evaluate(np.full((3, 12), -1))  # all unknown — no free component


def test_invalid_shape_raises():
    with pytest.raises(ValueError):
        evaluate(np.array([1, 2, 3]))  # 1D input


def test_result_structure():
    grid = np.zeros((10, 10), dtype=int)
    result = evaluate(grid)
    assert "passed" in result
    assert "results" in result
    assert isinstance(result["results"], list)
    assert len(result["results"]) > 0
