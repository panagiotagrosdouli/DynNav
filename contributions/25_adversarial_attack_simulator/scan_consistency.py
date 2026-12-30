"""Detect manipulated LiDAR scans from two consecutive scans (C25).

``attack_impact_evaluator.simple_attack_detector`` is given the clean scan, which
a robot never has, and was only ever run on attacks. This detector compares a
scan with the previous one after ego-motion compensation. Its limit is set on
clean pairs to a chosen false-alarm rate.
"""

from __future__ import annotations

import numpy as np

BINS = 72


def range_profile(points: np.ndarray) -> np.ndarray:
    """Nearest range per bearing bin; infinity where nothing returned."""
    xy = np.asarray(points, dtype=float)[:, :2]
    profile = np.full(BINS, np.inf)
    bearing = np.floor((np.arctan2(xy[:, 1], xy[:, 0]) + np.pi) / (2 * np.pi) * BINS).astype(int) % BINS
    np.minimum.at(profile, bearing, np.hypot(xy[:, 0], xy[:, 1]))
    return profile


def to_current_frame(points: np.ndarray, motion: np.ndarray) -> np.ndarray:
    """Move the previous scan into the current robot frame; motion = (dx, dy, dyaw)."""
    c, s = np.cos(motion[2]), np.sin(motion[2])
    return (np.asarray(points, dtype=float)[:, :2] - motion[:2]) @ np.array([[c, -s], [s, c]])


def inconsistency(previous: np.ndarray, current: np.ndarray, motion: np.ndarray, tolerance: float = 0.25) -> float:
    """Fraction of bearings whose range is unexplained by the neighbouring bearings."""
    before, now = range_profile(to_current_frame(previous, motion)), range_profile(current)
    near = np.stack([np.roll(before, k) for k in (-1, 0, 1)])
    low, high = near.min(0) - tolerance, near.max(0) + tolerance
    return float(np.mean((now < low) | (now > high)))


class ScanConsistencyDetector:
    def __init__(self, false_alarm_rate: float = 0.05):
        if not 0 < false_alarm_rate < 1:
            raise ValueError("false alarm rate must be between 0 and 1")
        self.false_alarm_rate = false_alarm_rate
        self.limit: float | None = None

    def calibrate(self, clean_scores) -> ScanConsistencyDetector:
        self.limit = float(np.quantile(np.asarray(clean_scores, dtype=float), 1 - self.false_alarm_rate, method="higher"))
        return self

    def detect(self, previous, current, motion) -> bool:
        if self.limit is None:
            raise RuntimeError("calibrate the detector on clean scan pairs first")
        return inconsistency(previous, current, motion) > self.limit
