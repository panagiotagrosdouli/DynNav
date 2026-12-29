"""Policy evaluation utilities for Contribution 21."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Callable

import numpy as np

from ppo_nav_agent import PPOAgent, PPOConfig, NavEnv


@dataclass
class PolicyResult:
    policy_name: str
    success_rate: float
    collision_rate: float
    mean_reward: float
    mean_steps: float
    mean_min_obstacle_distance: float
    shield_intervention_rate: float

    def to_dict(self) -> dict:
        return {
            "policy_name": self.policy_name,
            "success_rate": self.success_rate,
            "collision_rate": self.collision_rate,
            "mean_reward": self.mean_reward,
            "mean_steps": self.mean_steps,
            "mean_min_obstacle_distance": self.mean_min_obstacle_distance,
            "shield_intervention_rate": self.shield_intervention_rate,
        }


def evaluate_policy(
    name: str,
    action_fn: Callable[[np.ndarray], tuple[np.ndarray, bool]],
    cfg: PPOConfig,
    n_episodes: int = 30,
    seed: int = 0,
) -> PolicyResult:
    rng = np.random.default_rng(seed)
    successes = collisions = total_reward = total_steps = shields = 0
    min_dists: list[float] = []

    for ep in range(n_episodes):
        env = NavEnv(cfg, seed=int(rng.integers(0, 2**31)))
        obs = env.reset()
        ep_reward = 0.0
        ep_min_dist = float("inf")
        ep_shields = 0
        for _ in range(200):
            action, shielded = action_fn(obs)
            if shielded:
                ep_shields += 1
            obs, reward, done, _ = env.step(action)
            ep_reward += reward
            dist = float(np.linalg.norm(env.goal - env.pos))
            ep_min_dist = min(ep_min_dist, dist)
            if done:
                if dist < 0.15:
                    successes += 1
                break
        total_reward += ep_reward
        total_steps += env._step
        min_dists.append(ep_min_dist)
        shields += ep_shields

    n = n_episodes
    return PolicyResult(
        policy_name=name,
        success_rate=successes / n,
        collision_rate=collisions / n,
        mean_reward=total_reward / n,
        mean_steps=total_steps / n,
        mean_min_obstacle_distance=float(np.mean(min_dists)),
        shield_intervention_rate=shields / max(1, total_steps),
    )


def make_policy_actions(
    agent: PPOAgent,
) -> tuple[
    Callable[[np.ndarray], tuple[np.ndarray, bool]],
    Callable[[np.ndarray], tuple[np.ndarray, bool]],
    Callable[[np.ndarray], tuple[np.ndarray, bool]],
]:
    cfg = agent.cfg

    def ppo_action(obs: np.ndarray) -> tuple[np.ndarray, bool]:
        action, _, _ = agent.select_action(obs)
        return action, False

    def shielded_action(obs: np.ndarray) -> tuple[np.ndarray, bool]:
        action, _, _ = agent.select_action(obs)
        # Shield: clamp velocity near obstacles (obs[4] is a simple distance proxy)
        near_obstacle = abs(obs[cfg.obs_dim - 1]) > 0.8 if len(obs) > cfg.obs_dim - 1 else False
        if near_obstacle:
            action = action * 0.3
            return action, True
        return action, False

    def greedy_action(obs: np.ndarray) -> tuple[np.ndarray, bool]:
        # Use obs-relative goal (indices 2:4 in NavEnv)
        rel = obs[2:4] if len(obs) >= 4 else obs[:2]
        dist = float(np.linalg.norm(rel))
        if dist < 1e-6:
            return np.zeros(cfg.action_dim, dtype=np.float32), False
        direction = rel / dist
        speed = min(0.5, 0.6 * dist)
        action = np.zeros(cfg.action_dim, dtype=np.float32)
        action[:2] = direction[:2] * speed
        return action, False

    return ppo_action, shielded_action, greedy_action
