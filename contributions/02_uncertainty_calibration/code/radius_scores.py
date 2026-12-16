"""Held-out diagnostics for nonnegative displacement-error radii.

A radius is an upper quantile of a scalar nonnegative residual magnitude,
not a Gaussian standard deviation or a certified collision-free envelope.
"""
import numpy as np


def radius_diagnostics(errors, radii, level):
    e = np.asarray(errors, dtype=float)
    r = np.asarray(radii, dtype=float)
    if (e.ndim != 1 or e.shape != r.shape or not e.size
            or not np.isfinite(e).all() or not np.isfinite(r).all()
            or np.any(e < 0) or np.any(r < 0) or not 0 < level < 1):
        raise ValueError("invalid radius diagnostic inputs")
    residual = e - r
    # Pinball loss is a proper score for the target upper quantile.
    loss = np.maximum(level * residual, (level - 1) * residual)
    exceedance = np.maximum(residual, 0)
    return {
        "n": int(e.size),
        "covered": int(np.count_nonzero(e <= r)),
        "coverage": float(np.mean(e <= r)),
        "mean_radius_m": float(r.mean()),
        "mean_pinball_loss_m": float(loss.mean()),
        "mean_exceedance_m": float(exceedance.mean()),
        "max_exceedance_m": float(exceedance.max()),
    }


def motion_strata(fit_speed, test_speed):
    """Fixed fit-only median speed boundary; no test outcomes used."""
    a = np.asarray(fit_speed, dtype=float)
    b = np.asarray(test_speed, dtype=float)
    if any(v.ndim != 1 or not v.size or not np.isfinite(v).all() or np.any(v < 0) for v in (a, b)):
        raise ValueError("invalid motion strata")
    threshold = float(np.median(a))
    return threshold, {"at_or_below_fit_median": b <= threshold, "above_fit_median": b > threshold}
