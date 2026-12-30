import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from learned_motion import LearnedMotionModel, SimulatedRobot, kinematic_rollout, random_actions  # noqa: E402


def test_fitted_model_predicts_a_slipping_robot_better_than_kinematics():
    learned, ideal = [], []
    for seed in range(8):
        rng = np.random.default_rng(seed)
        robot = SimulatedRobot(rng)
        logs = [(robot.drive_log(a), a) for a in (random_actions(rng, 100) for _ in range(4))]
        actions = random_actions(rng, 40)
        truth = robot.drive_log(actions)[-1, :2]
        learned.append(np.linalg.norm(LearnedMotionModel().fit(logs).rollout(np.zeros(3), actions)[-1, :2] - truth))
        ideal.append(np.linalg.norm(kinematic_rollout(np.zeros(3), actions)[-1, :2] - truth))
    assert np.mean(learned) < 0.5 * np.mean(ideal)


def test_unfitted_model_refuses_to_predict():
    with pytest.raises(RuntimeError):
        LearnedMotionModel().rollout(np.zeros(3), np.zeros((2, 2)))
