"""Independent analytic and scale-invariant symmetry checks; synthetic only."""
import argparse
import hashlib
import importlib.util
import math
from pathlib import Path

import numpy as np


def verify(module):
    rng = np.random.default_rng(704)
    for i in range(64):
        n = 2 + i % 8
        residual = rng.normal(size=(n, 2))
        truth = np.zeros_like(residual)
        factors = rng.normal(size=(n, 2, 2))
        cov = factors @ factors.transpose(0, 2, 1) + np.eye(2) * .1
        scale, lag = 10. ** rng.uniform(-2, 2), 1 + i % (n - 1)
        a, b, c = cov[:, 0, 0], cov[:, 0, 1], cov[:, 1, 1]
        x, y = residual.T
        det = a * c - b * b
        nees = (c*x*x - 2*b*x*y + a*y*y) / det
        expected = {
            'mean_nees': float(np.mean(nees / scale)),
            'mean_nll': float(np.mean(math.log(2*math.pi) + .5*np.log(det)
                                      + math.log(scale) + .5*nees/scale)),
            'ate_translation_rmse': math.sqrt(sum(math.hypot(*v)**2 for v in residual)/n),
            'increment_translation_rmse': math.sqrt(sum(math.hypot(*v)**2 for v in
                                                        residual[lag:]-residual[:-lag])/(n-lag)),
            'coverage_50': float(np.mean(nees/scale <= -2*math.log(.5))),
            'coverage_95': float(np.mean(nees/scale <= -2*math.log(.05))),
        }
        got = module.evaluate_planar_gaussian(residual, truth, cov, scale=scale, lag=lag)
        for key, value in expected.items():
            assert math.isclose(got[key], value, rel_tol=1e-10, abs_tol=1e-12), (i, key, got[key], value)
        assert math.isclose(module.fit_covariance_scale(residual, truth, cov),
                            float(np.mean(nees)/2), rel_tol=1e-10)
    print('PASS: 64 independent analytic 2x2 covariance cases (448 metric assertions)')
    failures = 0
    for variance in (1., 1e-15):
        cov = np.tile(np.array([[1., .9], [0., 1.]]) * variance, (2, 1, 1))
        residual = np.tile([1., 0.], (2, 1))
        for name in ('evaluate_planar_gaussian', 'fit_covariance_scale'):
            try:
                getattr(module, name)(residual, np.zeros_like(residual), cov)
            except ValueError:
                print(f'PASS {name}: rejected nonsymmetric covariance at {variance}')
            else:
                failures += 1
                print(f'FAIL {name}: accepted nonsymmetric covariance at {variance}')
    print(f'{4-failures}/4 symmetry rejection checks passed')
    return int(bool(failures))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    args = parser.parse_args()
    payload = args.source.read_bytes()
    print('source Git blob:', hashlib.sha1(f'blob {len(payload)}\0'.encode() + payload).hexdigest())
    spec = importlib.util.spec_from_file_location('candidate_gaussian', args.source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return verify(module)


if __name__ == '__main__':
    raise SystemExit(main())
