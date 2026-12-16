"""Planar translation uncertainty metrics on externally aligned ground truth.

No pose alignment, timestamp interpolation, orientation or covariance inference.
The caller must supply independently measured, matched 2-D ground truth.
"""

import math

import numpy as np


def _whitened(estimate, truth, covariance):
    estimate, truth, cov = map(lambda a: np.asarray(a, dtype=float),
                               (estimate, truth, covariance))
    if (estimate.ndim != 2 or estimate.shape[1] != 2 or len(estimate) == 0
            or estimate.shape != truth.shape or cov.shape != (len(estimate), 2, 2)):
        raise ValueError("expected matched nonempty (n,2) positions and (n,2,2) covariances")
    if not all(np.isfinite(a).all() for a in (estimate, truth, cov)):
        raise ValueError("positions and covariance must be finite")
    if not np.allclose(cov, cov.swapaxes(1, 2), rtol=1e-10, atol=1e-12):
        raise ValueError("covariance must be symmetric")
    cov = (cov + cov.swapaxes(1, 2)) * .5
    try:
        chol = np.linalg.cholesky(cov)
    except np.linalg.LinAlgError as error:
        raise ValueError("covariance must be positive definite") from error
    residual = estimate - truth
    whitened = np.linalg.solve(chol, residual[..., None])[..., 0]
    nees = np.sum(whitened**2, axis=1)
    logdet = 2*np.log(np.diagonal(chol, axis1=1, axis2=2)).sum(axis=1)
    if not np.isfinite(nees).all() or not np.isfinite(logdet).all():
        raise ValueError("nonfinite Gaussian score")
    return residual, nees, logdet


def fit_covariance_scale(estimate, truth, covariance):
    """MLE of scalar alpha>0 in alpha*P, using calibration data only."""
    _, nees, _ = _whitened(estimate, truth, covariance)
    scale = float(nees.mean()/2)
    if not math.isfinite(scale) or scale <= 0:
        raise ValueError("no finite positive interior covariance-scale MLE")
    return scale


def evaluate_planar_gaussian(estimate, truth, covariance, *, scale=1.0, lag=1):
    """Evaluate frozen scale on matched test pairs; lag is a sample count.

    Increment RMSE compares world-frame translation increments, not full SE(2)
    relative pose error. Chi-square coverage assumes centered 2-D Gaussian errors.
    """
    if not math.isfinite(scale) or scale <= 0:
        raise ValueError("scale must be finite and positive")
    residual, nees, logdet = _whitened(estimate, truth, covariance)
    if type(lag) is not int or not 1 <= lag < len(residual):
        raise ValueError("lag must be a positive integer smaller than sample count")
    nees = nees/scale
    nll = .5*(2*math.log(2*math.pi)+logdet+2*math.log(scale)+nees)
    ate = np.sqrt(np.mean(np.sum(residual**2, axis=1)))
    increments = residual[lag:]-residual[:-lag]
    increment_rmse = np.sqrt(np.mean(np.sum(increments**2, axis=1)))
    if not all(np.isfinite(a).all() for a in (nees, nll, ate, increment_rmse)):
        raise ValueError("nonfinite evaluation score")
    return {"n": len(residual), "ate_translation_rmse": float(ate),
            "increment_translation_rmse": float(increment_rmse), "lag_samples": lag,
            "mean_nees": float(nees.mean()), "mean_nll": float(nll.mean()),
            "coverage_50": float(np.mean(nees <= -2*math.log(.5))),
            "coverage_95": float(np.mean(nees <= -2*math.log(.05)))}
