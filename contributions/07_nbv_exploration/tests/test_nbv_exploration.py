"""Tests for 07_nbv_exploration supplemental code."""
import sys
from pathlib import Path
import numpy as np

# Add the code/ directory itself — avoids shadowing stdlib 'code' as a package
_code_dir = str(Path(__file__).resolve().parents[1] / "code")
if _code_dir not in sys.path:
    sys.path.insert(0, _code_dir)

from nbv_irreversibility_scoring import (  # noqa: E402
    sample_candidates, local_mean, ig_surrogate_from_uncertainty as ig_surrogate
)


def _free_grid(size=20, seed=42):
    rng = np.random.default_rng(seed)
    grid = rng.random((size, size))
    return grid, grid < 0.7


def test_sample_candidates_count():
    rng = np.random.default_rng(0)
    grid, free = _free_grid()
    candidates = sample_candidates(rng, free, n=5)
    assert len(candidates) == 5
    for y, x in candidates:
        assert free[y, x], "sampled candidate must be in free space"


def test_local_mean_in_range():
    grid, _ = _free_grid()
    val = local_mean(grid, 10, 10, r=2)
    assert 0.0 <= val <= 1.0, f"local_mean={val} outside [0,1]"


def test_ig_surrogate_non_negative():
    grid, _ = _free_grid(size=15)
    val = ig_surrogate(grid, 7, 7, r=2)
    assert val >= 0.0, f"ig_surrogate={val} should be non-negative"
