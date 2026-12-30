"""The random readout cannot fire; the trained one detects and stays quiet."""

import sys
from pathlib import Path

import numpy as np
import pytest

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE), str(BASE / "experiments")]

import eval_trained_onset_latency as study  # noqa: E402
from neuromorphic_benchmark import evaluate_event_detector, moving_obstacle_frames, trained_readout  # noqa: E402
from neuromorphic_sensing import SNNObstacleDetector  # noqa: E402


def test_untrained_weights_cannot_reach_the_firing_current():
    detector = SNNObstacleDetector()
    assert np.maximum(detector.W, 0).sum(1).max() < detector.firing_current()


def test_readout_boundary_is_the_firing_current():
    for energy, fires in ((0.21, True), (0.19, False)):
        detector = SNNObstacleDetector(4, 4)
        detector.load_readout([10.0, 0.0], -2.0)
        surface = np.zeros((64, 64, 2))
        surface[..., 0] = energy
        assert bool(detector.detect(surface).max() > 0) is fires
    with pytest.raises(ValueError):
        detector.load_readout([1.0], 0.0)


@pytest.mark.parametrize("speed", [3, 6, 10])
def test_trained_readout_detects_motion_the_random_one_misses(speed):
    frames = moving_obstacle_frames(speed_px_per_frame=speed)
    assert not evaluate_event_detector(frames).detected
    assert evaluate_event_detector(frames, readout=trained_readout()).detected
    assert not evaluate_event_detector([frames[0]] * 8, readout=trained_readout()).detected


def test_splits_are_disjoint_and_scenes_reproducible():
    train, test = study.make_scenes(1, 20), study.make_scenes(2, 20)
    assert not {s.seed for s in train} & {s.seed for s in test}
    assert np.array_equal(test[1].frames(), test[1].frames())


def test_detection_before_onset_is_a_false_alarm_not_a_detection():
    scene = study.make_scenes(2, 2)[1]
    assert study.score(scene, [scene.onset_ms - 1, scene.onset_ms + 5]) == {
        "false_alarm": True, "detected": False, "latency_ms": None}
    assert study.score(scene, [scene.onset_ms])["latency_ms"] == 1.0
