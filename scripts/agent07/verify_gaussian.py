"""Independent analytic boundary verifier for planar Gaussian metrics.

Usage: python verify_gaussian.py /path/to/planar_gaussian_metrics.py
Fixtures are synthetic numerical contracts, not recorded-data evidence.
"""

import argparse
import hashlib
import importlib.util
import math
from pathlib import Path

import numpy as np


def verify(module):
    estimate = np.tile([1.0, 0.0], (4, 1))
    truth = np.zeros_like(estimate)
    failures = []
    for variance in (1.0, 1e-308):
        covariance = np.tile(np.eye(2) * variance, (4, 1, 1))
        # For residual (1,0) and covariance vI, use analytic scalar formulas.
        expected = {
            "mean_nees": 1.0 / variance,
            "mean_nll": math.log(2 * math.pi) + math.log(variance) + 0.5 / variance,
            "ate_translation_rmse": 1.0,
            "increment_translation_rmse": 0.0,
        }
        try:
            actual = module.evaluate_planar_gaussian(estimate, truth, covariance)
            for name, value in expected.items():
                observed = actual[name]
                if not math.isfinite(observed) or not math.isclose(observed, value, rel_tol=1e-12):
                    failures.append(f"variance={variance}: {name}={observed}, expected {value}")
        except (ValueError, FloatingPointError) as exc:
            failures.append(f"variance={variance}: evaluation raised {exc!r}")
        try:
            observed = module.fit_covariance_scale(estimate, truth, covariance)
            value = 0.5 / variance
            if not math.isfinite(observed) or not math.isclose(observed, value, rel_tol=1e-12):
                failures.append(f"variance={variance}: scale={observed}, expected {value}")
        except (ValueError, FloatingPointError) as exc:
            failures.append(f"variance={variance}: scale raised {exc!r}")
    for failure in failures:
        print(f"FAIL: {failure}")
    if failures:
        print(f"FAIL: {len(failures)} of 10 analytic metric checks")
        return 1
    print("PASS: 10 analytic metric checks (ordinary and extreme finite covariance)")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    args = parser.parse_args()
    payload = args.source.read_bytes()
    blob = hashlib.sha1(f"blob {len(payload)}\0".encode() + payload).hexdigest()
    print(f"source Git blob: {blob}", flush=True)
    spec = importlib.util.spec_from_file_location("candidate_gaussian", args.source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return verify(module)


if __name__ == "__main__":
    raise SystemExit(main())
