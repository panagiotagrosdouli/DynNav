"""C02 displacement-scale calibration on chronological paired observations."""
import bisect
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "contributions/02_uncertainty_calibration/code"))
from uncertainty_calibrator import GlobalScaleCalibrator, coverage, ece_abs_error  # noqa: E402


def evaluate(odom, truth):
    """Unique nearest stamps; no pose covariance or calibrated TF assumed.

    Rows are (time_ns, x, y). The radial displacement from the first matched
    pair is invariant to fixed planar rotation/translation. Different moving
    reference points and timing residuals can still affect this comparison.
    """
    for rows in (odom, truth):
        if not rows or any(not all(math.isfinite(x) for x in r) for r in rows):
            raise ValueError("invalid pose stream")
        if any(a[0] >= b[0] for a, b in zip(rows, rows[1:], strict=False)):
            raise ValueError("nonadvancing pose stamp")
    stamps = [r[0] for r in truth]
    pairs = []
    last = -1
    for o in odom:
        i = bisect.bisect_left(stamps, o[0])
        candidates = [j for j in (i-1, i) if last < j < len(truth) and j >= 0]
        if not candidates:
            continue
        j = min(candidates, key=lambda k: (abs(stamps[k]-o[0]), k))
        if abs(stamps[j]-o[0]) > 75_000_000:
            continue
        pairs.append((o, truth[j]))
        last = j
    if len(pairs) < 60:
        raise ValueError("fewer than 60 unique timestamp pairs")
    pred = np.array([math.dist(o[1:], pairs[0][0][1:]) for o, _ in pairs])
    target = np.array([math.dist(t[1:], pairs[0][1][1:]) for _, t in pairs])
    # Restrict to actual observed motion, not long idle periods. Criterion
    # declared in code, uses only odometry and not the residual outcomes.
    moving = np.flatnonzero(pred >= .03)
    if len(moving) < 40 or pred.max() < .30 or target.max() < .30:
        raise ValueError("insufficient measured displacement/pairs")
    # Keep one contiguous interval after first motion; retain final settling.
    start = int(moving[0])
    end = int(moving[-1]) + 1
    pred, target = pred[start:end], target[start:end]
    if len(pred) < 40:
        raise ValueError("insufficient post-motion pairs")
    residual = np.abs(pred-target)
    # A declared, untrained displacement error-scale proxy, NOT odom covariance.
    sigma = .01 + .05*pred
    split = len(pred)//2
    calibrator = GlobalScaleCalibrator().fit(residual[:split], sigma[:split])
    scaled = calibrator.transform(sigma[split:])
    raw = sigma[split:]
    test = residual[split:]

    def metrics(values):
        return dict(coverage_1x=coverage(test, values, 1.),
                    coverage_2x=coverage(test, values, 2.),
                    mean_scale_m=float(np.mean(values)),
                    ece_abs_error_m=ece_abs_error(test, values))

    return dict(paired_count=len(pairs), evaluated_count=len(pred),
                fit_count=split, later_test_count=len(test),
                maximum_header_difference_s=max(abs(o[0]-t[0]) for o,t in pairs)/1e9,
                max_odom_displacement_m=float(pred.max()),
                max_world_displacement_m=float(target.max()),
                scale_factor=calibrator.scale,
                test_mae_m=float(np.mean(test)), raw=metrics(raw),
                scaled=metrics(scaled),
                rows=[dict(odom_time_ns=o[0],truth_time_ns=t[0],
                           odom_xy_m=list(o[1:]),truth_xy_m=list(t[1:]))
                      for o,t in pairs],
                evaluated_pair_range=[start,end],
                scope="single simulated trajectory chronological holdout; error magnitude proxy, not covariance or Gaussian interval")
