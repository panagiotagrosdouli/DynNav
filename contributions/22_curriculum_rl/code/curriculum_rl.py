"""Curriculum reinforcement learning for DynNav Contribution 22."""

from __future__ import annotations

import csv
import enum
import math
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

import numpy as np

try:
    import torch
    import torch.nn as nn
    _TORCH = True
except ImportError:
    _TORCH = False


class CurriculumStrategy(enum.Enum):
    ADAPTIVE = "adaptive"
    FIXED = "fixed"
    REVERSE = "reverse"


@dataclass
class StageConfig:
    name: str
    goal_distance: float
    obstacle_density: float
    success_threshold: float = 0.7
    min_episodes: int = 20


STAGES: list[StageConfig] = [
    StageConfig("easy", 1.5, 0.0, 0.7, 20),
    StageConfig("medium", 3.0, 0.1, 0.65, 20),
    StageConfig("hard", 5.0, 0.2, 0.60, 30),
]


class CurriculumScheduler:
    def __init__(self, strategy: CurriculumStrategy = CurriculumStrategy.ADAPTIVE) -> None:
        self.strategy = strategy
        self._stages = STAGES
        if strategy == CurriculumStrategy.REVERSE:
            # The densest world from the first episode on; only the distance to the goal grows.
            dense = STAGES[-1].obstacle_density
            self._stages = [replace(stage, obstacle_density=dense) for stage in STAGES]
        self._stage_idx = 0
        self._window: list[float] = []
        self._window_size = 20

    @property
    def current_stage(self) -> StageConfig:
        return self._stages[self._stage_idx]

    def record(self, success: bool) -> bool:
        """Record episode result; return True if stage advanced."""
        self._window.append(float(success))
        if len(self._window) > self._window_size:
            self._window.pop(0)
        if self.strategy in (CurriculumStrategy.ADAPTIVE, CurriculumStrategy.REVERSE):
            return self._maybe_advance()
        return False

    def _maybe_advance(self) -> bool:
        cfg = self.current_stage
        if (
            self._stage_idx < len(self._stages) - 1
            and len(self._window) >= cfg.min_episodes
            and sum(self._window[-cfg.min_episodes:]) / cfg.min_episodes >= cfg.success_threshold
        ):
            self._stage_idx += 1
            self._window.clear()
            return True
        return False

    def stage_name(self) -> str:
        return self.current_stage.name


class _MLP:
    def __init__(self, in_dim: int, out_dim: int, hidden: int = 32) -> None:
        rng = np.random.default_rng(7)
        scale = math.sqrt(2 / in_dim)
        self.W1 = rng.standard_normal((hidden, in_dim)).astype(np.float32) * scale
        self.b1 = np.zeros(hidden, dtype=np.float32)
        self.W2 = rng.standard_normal((out_dim, hidden)).astype(np.float32) * math.sqrt(2 / hidden)
        self.b2 = np.zeros(out_dim, dtype=np.float32)
        self.lr = 3e-4

    def forward(self, x: np.ndarray) -> np.ndarray:
        h = np.tanh(x @ self.W1.T + self.b1)
        return h @ self.W2.T + self.b2

    def update(self, x: np.ndarray, target: np.ndarray) -> tuple[float, float]:
        h = np.tanh(x @ self.W1.T + self.b1)
        pred = h @ self.W2.T + self.b2
        err = pred - target
        loss = float(np.mean(err ** 2))

        dout = 2 * err / len(x)
        dW2 = dout.T @ h
        db2 = dout.sum(0)
        dh = dout @ self.W2
        dtanh = dh * (1 - h ** 2)
        dW1 = dtanh.T @ x
        db1 = dtanh.sum(0)

        self.W2 -= self.lr * dW2
        self.b2 -= self.lr * db2
        self.W1 -= self.lr * dW1
        self.b1 -= self.lr * db1

        l2 = float(np.sqrt(np.sum(dW1 ** 2) + np.sum(dW2 ** 2)))
        return loss, l2


def run_curriculum_training(
    n_episodes: int = 300,
    out_csv: str | None = None,
    seed: int = 42,
) -> list[dict[str, Any]]:
    rng = np.random.default_rng(seed)
    scheduler = CurriculumScheduler(CurriculumStrategy.ADAPTIVE)
    actor = _MLP(4, 2)
    critic = _MLP(4, 1)
    log: list[dict[str, Any]] = []

    for ep in range(n_episodes):
        stage = scheduler.current_stage
        goal_dist = stage.goal_distance

        # Synthetic episode
        obs = rng.uniform(-0.1, 0.1, 4).astype(np.float32)
        obs[2:4] = rng.uniform(goal_dist * 0.9, goal_dist * 1.1, 2).astype(np.float32)

        obs_batch: list[np.ndarray] = []
        act_batch: list[np.ndarray] = []
        rew_batch: list[float] = []
        ep_success = False

        for _ in range(50):
            action = actor.forward(obs) + rng.standard_normal(2).astype(np.float32) * 0.1
            dist = float(np.linalg.norm(obs[2:4]))
            reward = -dist * 0.1
            obs_batch.append(obs.copy())
            act_batch.append(action.copy())
            rew_batch.append(reward)
            obs[0:2] += action * 0.1
            obs[2:4] -= action * 0.1
            if dist < 0.2:
                ep_success = True
                break

        obs_arr = np.array(obs_batch, dtype=np.float32)
        targets = np.array(rew_batch, dtype=np.float32).reshape(-1, 1)
        value_loss, _ = critic.update(obs_arr, targets)
        policy_loss, l2 = actor.update(obs_arr, np.array(act_batch, dtype=np.float32))

        advanced = scheduler.record(ep_success)
        log.append({
            "episode": ep,
            "stage": scheduler.stage_name(),
            "success": ep_success,
            "value_loss": value_loss,
            "policy_loss": policy_loss,
            "policy_update_l2": l2,
            "stage_advanced": advanced,
        })

    if out_csv:
        p = Path(out_csv)
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(log[0].keys()))
            w.writeheader()
            w.writerows(log)

    return log
