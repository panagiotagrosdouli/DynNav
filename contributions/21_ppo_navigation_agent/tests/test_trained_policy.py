"""The retained policy must beat greedy; defaults must keep the original behaviour."""

import sys
from pathlib import Path

import numpy as np
import pytest

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE), str(BASE / "experiments")]

import train_ppo_policy as study  # noqa: E402
from ppo_nav_agent import NavEnv, PPOAgent, PPOConfig  # noqa: E402
from ppo_policy_evaluator import greedy_goal_action  # noqa: E402


def test_every_training_seed_beats_greedy_on_paired_held_out_episodes():
    greedy = study.summarise(study.evaluate(lambda o, e: greedy_goal_action(e, 1.0), 100))
    paths = sorted((BASE / "results" / "trained_policy").glob("*.npz"))
    assert len(paths) == 3
    for path in paths:
        actor = study.load_actor(path)
        result = study.summarise(study.evaluate(lambda o, e, a=actor: a(o), 100))
        assert result["success_rate"] > 0.85 > greedy["success_rate"] + 0.3
        assert result["collision_rate"] < 0.1


def test_default_reward_and_termination_are_unchanged():
    env = NavEnv(PPOConfig(obs_dim=13), seed=3)
    env.reset()
    env.obstacles = [env.robot_pos.copy()]
    _, reward, done, info = env.step(np.zeros(2))
    expected = -0.01 + 0.1 / (info["dist_goal"] + 0.1) - 0.5 * 1.5 - 5.0
    assert reward == pytest.approx(expected) and not done


def test_optional_training_settings():
    env = NavEnv(PPOConfig(obs_dim=13, terminate_on_collision=True, progress_reward=1.0), seed=3)
    env.reset()
    env.obstacles = [env.robot_pos.copy()]
    assert env.step(np.zeros(2))[2]
    pytest.importorskip("torch")
    with pytest.raises(ValueError, match="optimizer"):
        PPOAgent(PPOConfig(obs_dim=13, rollout_len=64, optimizer="other")).train(NavEnv(PPOConfig(obs_dim=13), seed=0), 1)


def test_adam_state_persists_between_updates():
    pytest.importorskip("torch")
    cfg = PPOConfig(obs_dim=13, hidden_dim=8, rollout_len=64, optimizer="adam")
    agent = PPOAgent(cfg)
    agent.train(NavEnv(cfg, seed=0), 2)
    assert agent._optimizer_states[0]["state"][0]["step"] == 2 * cfg.n_epochs
