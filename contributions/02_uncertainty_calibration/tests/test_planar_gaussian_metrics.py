"""Known-answer Gaussian likelihood and disjoint generated calibration/test data."""

import importlib.util
import math
import unittest
from pathlib import Path

import numpy as np

FILE = Path(__file__).resolve().parents[1] / "code" / "planar_gaussian_metrics.py"
SPEC = importlib.util.spec_from_file_location("planar_gaussian_metrics", FILE)
MOD = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MOD)


class GaussianMetricsTests(unittest.TestCase):
    def test_known_answer(self):
        truth = np.zeros((2, 2))
        estimate = np.array([[2., 0.], [0., 2.]])
        cov = np.tile(np.eye(2), (2, 1, 1))
        scale = MOD.fit_covariance_scale(estimate, truth, cov)
        self.assertEqual(scale, 2)
        r = MOD.evaluate_planar_gaussian(estimate, truth, cov, scale=scale)
        self.assertEqual(r['mean_nees'], 2)
        self.assertAlmostEqual(r['mean_nll'], math.log(2*math.pi)+math.log(2)+1)
        self.assertEqual(r['ate_translation_rmse'], 2)
        self.assertAlmostEqual(r['increment_translation_rmse'], math.sqrt(8))
        self.assertEqual(r['coverage_95'], 1)

    def test_anisotropic_covariance(self):
        cov = np.tile(np.array([[2., 1.], [1., 2.]]), (2, 1, 1))
        error = np.array([[1., 2.], [3., -1.]])
        expected = np.mean([e @ np.linalg.inv(p) @ e for e, p in zip(error, cov, strict=False)])
        r = MOD.evaluate_planar_gaussian(error, np.zeros_like(error), cov)
        self.assertAlmostEqual(r['mean_nees'], expected)

    def test_reject_invalid_covariances_and_scale(self):
        truth = np.zeros((2, 2))
        for p in (np.zeros((2, 2)), np.array([[1., 2.], [0., 1.]]),
                  np.diag([1., -1.]), np.full((2, 2), np.nan)):
            with self.assertRaises(ValueError):
                MOD.evaluate_planar_gaussian(truth, truth, np.tile(p, (2, 1, 1)))
        with self.assertRaises(ValueError):
            MOD.fit_covariance_scale(truth, truth, np.tile(np.eye(2), (2, 1, 1)))

    def test_finite_aggregate_despite_overflowing_raw_sum(self):
        estimate = np.tile([1., 0.], (4, 1))
        truth = np.zeros_like(estimate)
        covariance = np.tile(np.eye(2) * 1e-308, (4, 1, 1))
        with np.errstate(over="raise", invalid="raise"):
            r = MOD.evaluate_planar_gaussian(estimate, truth, covariance)
            scale = MOD.fit_covariance_scale(estimate, truth, covariance)
        self.assertTrue(math.isclose(r['mean_nees'], 1e308, rel_tol=1e-12))
        self.assertTrue(math.isclose(r['mean_nll'], 5e307, rel_tol=1e-12))
        self.assertTrue(math.isclose(scale, 5e307, rel_tol=1e-12))

    def test_large_finite_covariance_and_translation_rmse(self):
        estimate = np.tile([1e200, 0.], (4, 1))
        truth = np.zeros_like(estimate)
        covariance = np.tile(np.eye(2) * 1e308, (4, 1, 1))
        with np.errstate(over="raise", invalid="raise"):
            r = MOD.evaluate_planar_gaussian(estimate, truth, covariance)
        self.assertTrue(math.isclose(r['ate_translation_rmse'], 1e200, rel_tol=1e-12))
        self.assertTrue(math.isclose(r['mean_nees'], 1e92, rel_tol=1e-12))
        self.assertEqual(r['increment_translation_rmse'], 0.)

    def test_symmetry_validation_is_scale_invariant(self):
        estimate = np.tile([1., 0.], (2, 1))
        truth = np.zeros_like(estimate)
        for magnitude in (1e-200, 1e-15, 1., 1e150):
            bad = magnitude * np.array([[1., .9], [0., 1.]])
            good = magnitude * np.array([[1., .1], [.1, 1.]])
            for method in (MOD.evaluate_planar_gaussian, MOD.fit_covariance_scale):
                with self.subTest(magnitude=magnitude, method=method.__name__):
                    # Even a tiny matrix must not be masked by a larger batch member.
                    with self.assertRaisesRegex(ValueError, "symmetric"):
                        method(estimate, truth, np.stack((np.eye(2), bad)))
                    method(estimate, truth, np.stack((np.eye(2), good)))

    def test_disjoint_generated_samples(self):
        # Calibration and test RNGs are disjoint; no physical-data claim.
        cal = np.random.default_rng(42).normal(0, 2, (2000, 2))
        test = np.random.default_rng(43).normal(0, 2, (2000, 2))
        cov = np.tile(np.eye(2), (2000, 1, 1))
        scale = MOD.fit_covariance_scale(cal, np.zeros_like(cal), cov)
        before = MOD.evaluate_planar_gaussian(test, np.zeros_like(test), cov)
        after = MOD.evaluate_planar_gaussian(test, np.zeros_like(test), cov, scale=scale)
        self.assertLess(abs(after['mean_nees']-2), abs(before['mean_nees']-2))
        self.assertLess(after['mean_nll'], before['mean_nll'])
        self.assertTrue(.90 < after['coverage_95'] < .99)


if __name__ == "__main__":
    unittest.main()
