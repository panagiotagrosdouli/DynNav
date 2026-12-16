"""Regression: cached neural scores must not leak between model revisions."""

import importlib.util
import sys
import unittest
from pathlib import Path

import numpy as np

FILE = Path(__file__).resolve().parents[1] / "code" / "ergo_optimal.py"
SPEC = importlib.util.spec_from_file_location("ergo_cache_reference", FILE)
MOD = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MOD
SPEC.loader.exec_module(MOD)


class PredictorCacheTests(unittest.TestCase):
    def test_predictor_identity_change(self):
        grid = np.zeros((5, 5), dtype=int)
        cache = MOD.ExactMapCache()
        def first(*_):
            return 1.0
        def second(*_):
            return 2.0
        a = MOD.search(grid, (0, 0), (4, 4), first, budget=100, cache=cache)
        b = MOD.search(grid, (0, 0), (4, 4), second, budget=100, cache=cache)
        self.assertGreater(a.neural_calls, 0)
        self.assertGreater(b.neural_calls, 0)
        self.assertEqual(b.cache_hits, 0)
        self.assertEqual(set(cache.values.values()), {2.0})
        self.assertEqual(len(b.path)-1, 8)

    def test_mutable_model_revision_and_warm_cache(self):
        grid = np.zeros((5, 5), dtype=int)
        cache = MOD.ExactMapCache()
        state = [1.0]
        def model(*_):
            return state[0]
        opts = dict(budget=100, cache=cache)
        MOD.search(grid, (0, 0), (4, 4), model, predictor_version="v1", **opts)
        warm = MOD.search(grid, (0, 0), (4, 4), model, predictor_version="v1", **opts)
        self.assertEqual(warm.neural_calls, 0)
        self.assertGreater(warm.cache_hits, 0)
        state[0] = 3.0
        cold = MOD.search(grid, (0, 0), (4, 4), model, predictor_version="v2", **opts)
        self.assertGreater(cold.neural_calls, 0)
        self.assertEqual(cold.cache_hits, 0)
        self.assertEqual(set(cache.values.values()), {3.0})
        self.assertEqual(len(cold.path)-1, 8)


if __name__ == "__main__":
    unittest.main()
