"""Planar translation uncertainty metrics on externally aligned ground truth.

No pose alignment, timestamp interpolation, orientation or covariance inference.
The caller must supply independently measured, matched 2-D ground truth.
"""

import math

import numpy as np


def _finite_mean(values):
    """Scale before reduction: finite means need not have finite raw sums."""
    magnitude = float(np.max(np.abs(values)))
    if not math.isfinite(magnitude):
        raise ValueError("nonfinite values in mean")
    if magnitude == 0.0:
        return 0.0
    result = magnitude * float(np.mean(values / magnitude))
    if not math.isfinite(result):
        raise ValueError("nonfinite mean")
    return result


def _translation_rmse(vectors):
    """Scale before squaring to avoid avoidable overflow/underflow."""
    magnitude = float(np.max(np.abs(vectors)))
    if not math.isfinite(magnitude):
        raise ValueError("nonfinite translation residual")
    if magnitude == 0.0:
        return 0.0
    normalized = vectors / magnitude
    result = magnitude * math.sqrt(float(np.mean(np.sum(normalized**2, axis=1))))
    if not math.isfinite(result):
        raise ValueError("nonfinite translation RMSE")
    return result


def _whitened(estimate, truth, covariance):
    estimate, truth, cov = map(lambda a: np.asarray(a, dtype=float),
                               (estimate, truth, covariance))
    if (estimate.ndim != 2 or estimate.shape[1] != 2 or len(estimate) == 0
            or estimate.shape != truth.shape or cov.shape != (len(estimate), 2, 2)):
        raise ValueError("expected matched nonempty (n,2) positions and (n,2,2) covariances")
    if not all(np.isfinite(a).all() for a in (estimate, truth, cov)):
        raise ValueError("positions and covariance must be finite")
    # Compare each matrix in dimensionless units. A fixed tolerance on raw
    # entries would silently accept large relative asymmetry at small scales.
    magnitude = np.max(np.abs(cov), axis=(1, 2), keepdims=True)
    normalized = cov / np.where(magnitude > 0, magnitude, 1.0)
    if not np.allclose(normalized, normalized.swapaxes(1, 2), rtol=1e-10, atol=1e-12):
        raise ValueError("covariance must be symmetric")
    transpose = cov.swapaxes(1, 2)
    # Preserve equal subnormal entries; halve unequal operands before addition.
    cov = np.where(cov == transpose, cov, cov * .5 + transpose * .5)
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
    scale = _finite_mean(nees) / 2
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
    ate = _translation_rmse(residual)
    increments = residual[lag:]-residual[:-lag]
    increment_rmse = _translation_rmse(increments)
    if not all(np.isfinite(a).all() for a in (nees, nll, ate, increment_rmse)):
        raise ValueError("nonfinite evaluation score")
    return {"n": len(residual), "ate_translation_rmse": float(ate),
            "increment_translation_rmse": float(increment_rmse), "lag_samples": lag,
            "mean_nees": _finite_mean(nees), "mean_nll": _finite_mean(nll),
            "coverage_50": float(np.mean(nees <= -2*math.log(.5))),
            "coverage_95": float(np.mean(nees <= -2*math.log(.05)))}
