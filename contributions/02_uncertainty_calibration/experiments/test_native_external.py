import unittest

import numpy as np
import torch
from eval_mrclam_native_external import LEVELS, frozen_predictions, score
from torch import nn


class FrozenTests(unittest.TestCase):
    def setUp(self):
        torch.manual_seed(7)
        model = nn.Sequential(nn.Linear(2, 64), nn.ReLU(), nn.Dropout(.1), nn.Linear(64, 64), nn.ReLU(), nn.Dropout(.1), nn.Linear(64, 1))
        self.ck = dict(model_state_dict=model.state_dict(), center=[0, 0], scale=[1, 1], target_scale=1., seed=7,
                       log_mu=[0, 0, 0], log_sd=[1, 1, 1], log_beta=[0, 0, 0, 0])
        self.fold = dict(seed=7, levels={l: [[.1, .2, .3]] * 4 for l in LEVELS})
        self.rows = np.array([[.1, .2, .05], [.3, .4, .2], [.4, .3, .4]])

    def test_repeat(self):
        self.assertEqual(score(self.rows, self.ck, self.fold), score(self.rows, self.ck, self.fold))

    def test_fixed_counts(self):
        rows = score(self.rows, self.ck, self.fold)
        self.assertEqual(len(rows), 24)
        self.assertEqual([r['covered'] for r in rows[:2]], [1, 2])

    def test_no_outcome_leakage(self):
        a = score(self.rows, self.ck, self.fold)
        b = score(self.rows + [0, 0, 100], self.ck, self.fold)
        self.assertEqual([r['mean_radius_m'] for r in a], [r['mean_radius_m'] for r in b])
        self.assertTrue(all(r['covered'] == 0 for r in b))

    def test_max_group(self):
        rows = score(self.rows, self.ck, self.fold)
        for a, b in zip(rows[::2], rows[1::2], strict=False):
            self.assertLessEqual(a['covered'], b['covered'])
            self.assertLessEqual(a['mean_radius_m'], b['mean_radius_m'])

    def test_bad_rows(self):
        with self.assertRaises(ValueError):
            score([[0, 0, float('nan')]], self.ck, self.fold)

    def test_wrong_seed(self):
        with self.assertRaises(ValueError):
            score(self.rows, self.ck, dict(self.fold, seed=8))

    def test_invalid_quantile(self):
        f = dict(self.fold, levels={l: [[.5, .2, .3]] * 4 for l in LEVELS})
        with self.assertRaises(ValueError):
            score(self.rows, self.ck, f)

    def test_features_only(self):
        with self.assertRaises(ValueError):
            frozen_predictions(self.ck, self.rows)


if __name__ == '__main__':
    torch.set_num_threads(1)
    unittest.main()
