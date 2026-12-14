"""Software controls, not physical or real-data validation."""
import importlib.util
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("torch")

ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / 'experiments' / 'eval_native_cross_site.py'
if not RUNNER.is_file():
    RUNNER = Path(__file__).with_name('eval_native_cross_site.py')
SPEC = importlib.util.spec_from_file_location('c01_native_cross_site', RUNNER)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


@pytest.mark.parametrize('seed', range(5))
def test_manhattan_primary_matches_bfs(seed):
    rng = np.random.default_rng(seed)
    g = MODULE.Grid((rng.random((12, 14)) > .2).astype(np.uint8))
    t = g.largest[0]
    oracle = g.bfs(t)
    pred = rng.uniform(-100, 100, g.n)
    for s, d in oracle.items():
        assert g.search(s, t, 'manhattan')[0] == d
        assert g.search(s, t, 'tie', pred)[0] == d


def test_features_and_trace():
    grid = MODULE.Grid(np.ones((3, 3), dtype=np.uint8))
    np.testing.assert_allclose(grid.features([4], 8)[0], [1, 1, np.sqrt(2), 2, 1, 4, 0, 0, 0, .5, .5])
    assert list(MODULE.trace(0, 0, 2, 2)) == [(0, 0), (1, 1), (2, 2)]


def test_source_digest_rejects_wrong_input(tmp_path):
    path = tmp_path / 'scan.json'
    path.write_text('{}')
    with pytest.raises(ValueError, match='source blob mismatch'):
        MODULE.reconstruct(path, '0' * 40)
