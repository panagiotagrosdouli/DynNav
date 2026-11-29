"""PPO must change parameters using real gradients, including truncated GAE."""

import importlib.util
from pathlib import Path
import sys

import numpy as np
import pytest

pytest.importorskip("torch")
path = Path(__file__).resolve().parents[1] / "ppo_nav_agent.py"
spec = importlib.util.spec_from_file_location("c21_actual_ppo", path)
module = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = module
spec.loader.exec_module(module)


def test_policy_learns_directional_bandit_signal_and_critic_updates():
    cfg = module.PPOConfig(
        obs_dim=2, action_dim=1, hidden_dim=8, lr_actor=0.05, lr_critic=0.05, n_epochs=4, batch_size=64
    )
    agent = module.PPOAgent(cfg)
    obs = np.array([0.4, -0.2])
    before = agent.actor.forward(obs)[0].item()
    critic_before = agent.critic.out.W.copy()
    for _ in range(5):
        agent.buffer.clear()
        actions = []
        for _ in range(64):
            action, log_prob, value = agent.select_action(obs)
            actions.append(action.item())
            agent.buffer.add(obs, action, log_prob, action.item(), value, 1.0)
        result = agent.update(np.asarray(actions), np.asarray(actions))
        assert all(np.isfinite(v) for v in result.values())
    assert agent.actor.forward(obs)[0].item() > before + 0.1
    assert not np.array_equal(critic_before, agent.critic.out.W)


def test_gae_bootstraps_truncation_but_not_terminal_episode():
    buffer = module.RolloutBuffer()
    buffer.add(np.zeros(2), np.zeros(1), 0, 1, 0.5, 0.0)
    advantage, _ = buffer.compute_gae(2.0, 0.9, 0.95)
    assert advantage[0] == pytest.approx(2.3)
    buffer.dones[0] = 1.0
    advantage, _ = buffer.compute_gae(2.0, 0.9, 0.95)
    assert advantage[0] == pytest.approx(0.5)


def test_rollouts_are_reproducible_from_seed():
    cfg = module.PPOConfig(obs_dim=13)
    a, b = module.NavEnv(cfg, seed=13), module.NavEnv(cfg, seed=13)
    np.testing.assert_array_equal(a.reset(), b.reset())
    for _ in range(5):
        x, r, done, _ = a.step(np.array([0.1, 0.2]))
        y, s, other, _ = b.step(np.array([0.1, 0.2]))
        np.testing.assert_array_equal(x, y)
        assert (r, done) == (s, other)


def test_one_step_policy_gradient_matches_analytic_gaussian_bias_derivative():
    cfg = module.PPOConfig(obs_dim=1, action_dim=1, hidden_dim=1, lr_actor=0.1,
                           n_epochs=1, batch_size=2, entropy_coef=0.0, value_coef=0.0,
                           max_grad_norm=10.0)
    agent = module.PPOAgent(cfg)
    for network in (agent.actor, agent.critic):
        for layer in (network.l1, network.l2, network.out):
            layer.W[:] = 0.0
            layer.b[:] = 0.0
    agent.actor.log_std[:] = 0.0
    # At mean=0, std=1, d log pi(a)/d bias = a. With advantages
    # [+1,-1], both samples imply a +1 ascent gradient for the mean bias.
    old_log = -0.5 - 0.5 * np.log(2 * np.pi)
    for action in [1.0, -1.0]:
        agent.buffer.add(np.array([0.0]), np.array([action]), old_log, 0.0, 0.0, 1.0)
    agent.update(np.array([1.0, -1.0]), np.zeros(2))
    assert agent.actor.out.b[0] == pytest.approx(0.1, abs=1e-8)


def test_incomplete_rollout_reports_partial_metrics_not_zero_episode_mean():
    cfg = module.PPOConfig(obs_dim=13, rollout_len=1)
    agent = module.PPOAgent(cfg)
    stats = agent.collect_rollout(module.NavEnv(cfg, seed=19))

    assert stats["n_episodes"] == 0
    assert stats["mean_ep_reward"] is None
    assert stats["mean_ep_length"] is None
    assert stats["partial_rollout_length"] == 1
    assert stats["partial_rollout_reward"] is not None
    assert stats["rollout_ended_mid_episode"] is True
