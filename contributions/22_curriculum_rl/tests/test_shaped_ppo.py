import sys
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("torch")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
from compare_shaped_ppo import ShapedCurriculumEnv, scheduler, train  # noqa: E402


def test_reward_pays_for_progress_not_for_standing_still():
    env = ShapedCurriculumEnv(scheduler("fixed_target"), obs_dim=6, seed=1)
    env.reset()
    env.obstacles, env.obs_velocities = [], []
    env.robot_pos, env.goal_pos = np.array([5.0, 5.0]), np.array([10.0, 5.0])
    assert env.step(np.zeros(2))[1] < 0 < env.step(np.array([1.0, 0.0]))[1]


def test_conditions_start_from_the_same_weights():
    a, b = train("adaptive", 3, 0), train("fixed_target", 3, 0)
    assert np.array_equal(a.actor.l1.W, b.actor.l1.W)
    with pytest.raises(ValueError):
        scheduler("other")
