import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scan_consistency import ScanConsistencyDetector, inconsistency, to_current_frame  # noqa: E402


def ring(radius=3.0):
    angle = (np.arange(720) + 0.5) * np.pi / 360 - np.pi
    return np.column_stack([radius * np.cos(angle), radius * np.sin(angle), np.zeros(720)])


def test_motion_is_compensated_and_changes_are_counted():
    motion = np.array([0.3, -0.2, 0.4])
    world = ring()
    seen = np.column_stack([to_current_frame(world, motion), np.zeros(len(world))])
    assert inconsistency(world, seen, motion) == 0.0
    bearing = np.arctan2(world[:, 1], world[:, 0])
    assert inconsistency(world, world[np.abs(bearing) > np.pi / 4], np.zeros(3)) == pytest.approx(0.25, abs=0.03)


def test_limit_comes_from_clean_pairs():
    detector = ScanConsistencyDetector(0.05)
    with pytest.raises(RuntimeError):
        detector.detect(ring(), ring(), np.zeros(3))
    detector.calibrate(np.linspace(0, 0.1, 101))
    assert not detector.detect(ring(), ring(), np.zeros(3))
    assert detector.detect(ring(), ring(2.0), np.zeros(3))
