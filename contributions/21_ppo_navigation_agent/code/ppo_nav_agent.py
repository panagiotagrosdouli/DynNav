"""PPO navigation agent for DynNav Contribution 21."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import Any

import numpy as np

try:
    import torch
    import torch.nn as nn

    _TORCH = True
except ImportError:
    _TORCH = False


@dataclass
class PPOConfig:
    obs_dim: int = 14
    action_dim: int = 2
    hidden_dim: int = 64
    lr_actor: float = 3e-4
    lr_critic: float = 1e-3
    gamma: float = 0.99
    gae_lambda: float = 0.95
    clip_eps: float = 0.2
    n_epochs: int = 4
    batch_size: int = 64
    rollout_len: int = 128
    max_grad_norm: float = 0.5
    entropy_coef: float = 0.01
    value_loss_coef: float = 0.5


class _Linear:
    """Minimal numpy linear layer."""

    def __init__(self, in_dim: int, out_dim: int, rng: np.random.Generator) -> None:
        scale = math.sqrt(2.0 / in_dim)
        self.W = rng.standard_normal((out_dim, in_dim)).astype(np.float32) * scale
        self.b = np.zeros(out_dim, dtype=np.float32)

    def __call__(self, x: np.ndarray) -> np.ndarray:
        return x @ self.W.T + self.b


class _NumpyActor:
    def __init__(self, cfg: PPOConfig) -> None:
        rng = np.random.default_rng(42)
        self.h1 = _Linear(cfg.obs_dim, cfg.hidden_dim, rng)
        self.h2 = _Linear(cfg.hidden_dim, cfg.hidden_dim, rng)
        self.out = _Linear(cfg.hidden_dim, cfg.action_dim, rng)
        self.log_std = np.zeros(cfg.action_dim, dtype=np.float32) - 0.5
        self._params = [self.h1, self.h2, self.out]

    def forward(self, obs: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        x = np.tanh(self.h1(obs))
        x = np.tanh(self.h2(x))
        mean = self.out(x)
        return mean, np.exp(self.log_std)


class _NumpyCritic:
    def __init__(self, cfg: PPOConfig) -> None:
        rng = np.random.default_rng(99)
        self.h1 = _Linear(cfg.obs_dim, cfg.hidden_dim, rng)
        self.h2 = _Linear(cfg.hidden_dim, cfg.hidden_dim, rng)
        self.out = _Linear(cfg.hidden_dim, 1, rng)

    def forward(self, obs: np.ndarray) -> float:
        x = np.tanh(self.h1(obs))
        x = np.tanh(self.h2(x))
        return self.out(x)[0]


class RolloutBuffer:
    def __init__(self) -> None:
        self.obs: list[np.ndarray] = []
        self.actions: list[np.ndarray] = []
        self.log_probs: list[float] = []
        self.rewards: list[float] = []
        self.values: list[float] = []
        self.dones: list[float] = []

    def add(
        self,
        obs: np.ndarray,
        action: np.ndarray,
        log_prob: float,
        reward: float,
        value: float,
        done: float,
    ) -> None:
        self.obs.append(obs)
        self.actions.append(action)
        self.log_probs.append(log_prob)
        self.rewards.append(reward)
        self.values.append(value)
        self.dones.append(done)

    def clear(self) -> None:
        self.__init__()

    def compute_gae(
        self, last_value: float, gamma: float, gae_lambda: float
    ) -> tuple[np.ndarray, np.ndarray]:
        n = len(self.rewards)
        advantages = np.zeros(n, dtype=np.float32)
        gae = 0.0
        for t in reversed(range(n)):
            next_val = last_value if t == n - 1 else self.values[t + 1]
            done_mask = 1.0 - self.dones[t]
            delta = self.rewards[t] + gamma * next_val * done_mask - self.values[t]
            gae = delta + gamma * gae_lambda * done_mask * gae
            advantages[t] = gae
        returns = advantages + np.array(self.values, dtype=np.float32)
        return advantages, returns


class NavEnv:
    """Minimal 2-D navigation environment for PPO testing."""

    def __init__(self, cfg: PPOConfig, seed: int = 0) -> None:
        self.cfg = cfg
        self.rng = np.random.default_rng(seed)
        self.pos = np.zeros(2, dtype=np.float32)
        self.goal = np.array([3.0, 0.0], dtype=np.float32)
        self._step = 0

    def reset(self) -> np.ndarray:
        self.pos = self.rng.uniform(-0.1, 0.1, 2).astype(np.float32)
        self._step = 0
        return self._obs()

    def _obs(self) -> np.ndarray:
        rel = self.goal - self.pos
        obs = np.concatenate([self.pos, rel, [self._step / 200.0]])
        pad = self.cfg.obs_dim - len(obs)
        return np.concatenate([obs, np.zeros(max(0, pad))]).astype(np.float32)

    def step(self, action: np.ndarray) -> tuple[np.ndarray, float, bool, dict]:
        self.pos = self.pos + np.clip(action[:2], -0.5, 0.5) * 0.1
        self._step += 1
        dist = float(np.linalg.norm(self.goal - self.pos))
        reward = -dist * 0.1
        done = dist < 0.15 or self._step >= 200
        return self._obs(), reward, done, {}


class PPOAgent:
    """PPO agent.  Uses torch when available, falls back to numpy."""

    def __init__(self, cfg: PPOConfig | None = None) -> None:
        self.cfg = cfg or PPOConfig()
        self.buffer = RolloutBuffer()

        if _TORCH:
            self._init_torch()
        else:
            self._init_numpy()

    # --- torch path ---
    def _init_torch(self) -> None:
        cfg = self.cfg
        self.actor = nn.Sequential(
            nn.Linear(cfg.obs_dim, cfg.hidden_dim),
            nn.Tanh(),
            nn.Linear(cfg.hidden_dim, cfg.hidden_dim),
            nn.Tanh(),
            nn.Linear(cfg.hidden_dim, cfg.action_dim),
        )
        self.critic = nn.Sequential(
            nn.Linear(cfg.obs_dim, cfg.hidden_dim),
            nn.Tanh(),
            nn.Linear(cfg.hidden_dim, cfg.hidden_dim),
            nn.Tanh(),
            nn.Linear(cfg.hidden_dim, 1),
        )
        self.log_std = nn.Parameter(torch.zeros(cfg.action_dim) - 0.5)
        self.opt_actor = torch.optim.Adam(
            list(self.actor.parameters()) + [self.log_std], lr=cfg.lr_actor
        )
        self.opt_critic = torch.optim.Adam(self.critic.parameters(), lr=cfg.lr_critic)

    def _init_numpy(self) -> None:
        self.actor = _NumpyActor(self.cfg)
        self.critic = _NumpyCritic(self.cfg)

    def select_action(
        self, obs: np.ndarray
    ) -> tuple[np.ndarray, float, float]:
        if _TORCH:
            with torch.no_grad():
                obs_t = torch.FloatTensor(obs)
                mean = self.actor(obs_t)
                std = torch.exp(self.log_std)
                dist = torch.distributions.Normal(mean, std)
                action = dist.sample()
                log_prob = dist.log_prob(action).sum().item()
                value = self.critic(obs_t).squeeze().item()
            return action.numpy(), log_prob, value
        else:
            mean, std = self.actor.forward(obs)
            noise = np.random.randn(*mean.shape).astype(np.float32)
            action = mean + std * noise
            log_prob = float(-0.5 * np.sum((noise ** 2) + 2 * np.log(std) + math.log(2 * math.pi)))
            value = self.critic.forward(obs)
            return action, log_prob, value

    def update(
        self, last_obs: np.ndarray | None = None, last_rewards: np.ndarray | None = None
    ) -> dict[str, float]:
        """Single PPO update over the current buffer."""
        cfg = self.cfg
        last_value = 0.0
        if _TORCH and last_obs is not None:
            with torch.no_grad():
                last_value = self.critic(torch.FloatTensor(last_obs[:cfg.obs_dim] if hasattr(last_obs, '__len__') and len(last_obs) >= cfg.obs_dim else np.zeros(cfg.obs_dim))).item()

        advantages, returns = self.buffer.compute_gae(last_value, cfg.gamma, cfg.gae_lambda)
        advantages = (advantages - advantages.mean()) / (advantages.std() + 1e-8)

        obs_arr = np.array(self.buffer.obs, dtype=np.float32)
        act_arr = np.array(self.buffer.actions, dtype=np.float32)
        old_lp = np.array(self.buffer.log_probs, dtype=np.float32)

        if _TORCH:
            return self._update_torch(obs_arr, act_arr, old_lp, advantages, returns)
        return {"policy_loss": 0.0, "value_loss": 0.0, "entropy": 0.0}

    def _update_torch(
        self,
        obs: np.ndarray,
        actions: np.ndarray,
        old_lp: np.ndarray,
        advantages: np.ndarray,
        returns: np.ndarray,
    ) -> dict[str, float]:
        cfg = self.cfg
        obs_t = torch.FloatTensor(obs)
        act_t = torch.FloatTensor(actions)
        old_lp_t = torch.FloatTensor(old_lp)
        adv_t = torch.FloatTensor(advantages)
        ret_t = torch.FloatTensor(returns)

        total_policy = total_value = total_entropy = 0.0
        n = len(obs)
        for _ in range(cfg.n_epochs):
            idx = torch.randperm(n)
            for start in range(0, n, cfg.batch_size):
                b = idx[start : start + cfg.batch_size]
                mean = self.actor(obs_t[b])
                std = torch.exp(self.log_std)
                dist = torch.distributions.Normal(mean, std)
                lp = dist.log_prob(act_t[b]).sum(-1)
                entropy = dist.entropy().sum(-1).mean()
                ratio = torch.exp(lp - old_lp_t[b])
                adv = adv_t[b]
                clip_ratio = torch.clamp(ratio, 1 - cfg.clip_eps, 1 + cfg.clip_eps)
                policy_loss = -torch.min(ratio * adv, clip_ratio * adv).mean()
                value_pred = self.critic(obs_t[b]).squeeze()
                value_loss = nn.functional.mse_loss(value_pred, ret_t[b])
                loss = policy_loss + cfg.value_loss_coef * value_loss - cfg.entropy_coef * entropy
                self.opt_actor.zero_grad()
                self.opt_critic.zero_grad()
                loss.backward()
                nn.utils.clip_grad_norm_(
                    list(self.actor.parameters()) + [self.log_std], cfg.max_grad_norm
                )
                nn.utils.clip_grad_norm_(self.critic.parameters(), cfg.max_grad_norm)
                self.opt_actor.step()
                self.opt_critic.step()
                total_policy += policy_loss.item()
                total_value += value_loss.item()
                total_entropy += entropy.item()

        steps = cfg.n_epochs * math.ceil(len(obs) / cfg.batch_size)
        return {
            "policy_loss": total_policy / steps,
            "value_loss": total_value / steps,
            "entropy": total_entropy / steps,
        }
