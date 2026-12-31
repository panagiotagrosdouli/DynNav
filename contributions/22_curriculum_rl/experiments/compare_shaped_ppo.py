"""Curriculum versus target-only PPO with a reward that both can learn from (C22).

``compare_actual_ppo.py`` keeps the original reward, which pays for standing near
the goal: neither condition ever reached the goal, so it could not compare them.
Here both conditions are paid for progress and arrival, start from the same
weights and use the same number of environment steps. The observation holds the
goal direction but no obstacles, so this measures learning speed, not avoidance.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
for folder in (ROOT, ROOT.parent / "21_ppo_navigation_agent"):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

from curriculum_rl import (  # noqa: E402
    CURRICULUM_STAGES,
    CurriculumNavEnv,
    CurriculumScheduler,
    CurriculumStrategy,
)
from ppo_nav_agent import PPOAgent, PPOConfig  # noqa: E402


class ShapedCurriculumEnv(CurriculumNavEnv):
    """Pay for distance gained and for arrival instead of for being near the goal."""

    def step(self, action):
        before = float(np.linalg.norm(self.robot_pos - self.goal_pos))
        obs, reward, done, info = super().step(action)
        gained = before - info["dist_goal"]
        return obs, reward - 0.1 / (info["dist_goal"] + 0.1) + gained + 5.0 * info["success"], done, info


def scheduler(strategy: str) -> CurriculumScheduler:
    if strategy == "adaptive":
        return CurriculumScheduler(strategy=CurriculumStrategy.ADAPTIVE, window_size=25)
    if strategy == "fixed_target":
        return CurriculumScheduler(stages=[CURRICULUM_STAGES[-1]], strategy=CurriculumStrategy.FIXED)
    raise ValueError(f"unsupported strategy: {strategy}")


def train(strategy: str, seed: int, updates: int, environment=ShapedCurriculumEnv) -> PPOAgent:
    """Train for ``updates`` rollouts of 2048 environment steps."""
    agent = PPOAgent(PPOConfig(obs_dim=6, hidden_dim=32, rollout_len=2048, batch_size=128, n_epochs=8, gamma=0.98,
                               entropy_coef=0.001, optimizer="adam"))
    layers = [getattr(net, name) for net in (agent.actor, agent.critic) for name in ("l1", "l2", "out")]
    for index, layer in enumerate(layers):
        layer.W = np.random.default_rng([seed, index]).standard_normal(layer.W.shape) / np.sqrt(layer.W.shape[0])
    agent.actor.out.W *= 0.01
    agent._rng = np.random.default_rng(seed)
    agent.train(environment(scheduler(strategy), obs_dim=6, seed=seed), n_updates=updates)
    return agent


def evaluate(agent: PPOAgent, seeds: list[int]) -> list[tuple[bool, int]]:
    """(reached goal, steps used) on the hardest stage; a failure uses all 300 steps."""
    rows = []
    for seed in seeds:
        env, done, info = CurriculumNavEnv(scheduler("fixed_target"), obs_dim=6, seed=seed), False, {}
        obs = env.reset()
        while not done:
            obs, _, done, info = env.step(agent.actor.forward(obs)[0])
        rows.append((bool(info["success"]), env.steps))
    return rows
