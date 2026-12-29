"""Byzantine-fault-tolerant swarm consensus for DynNav Contribution 26."""

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from typing import Any

import numpy as np


class FaultType(enum.Enum):
    NONE = "none"
    BYZANTINE = "byzantine"
    SILENT = "silent"
    PACKET_LOSS = "packet_loss"


@dataclass
class SwarmAgent:
    agent_id: int
    position: np.ndarray
    is_byzantine: bool = False
    is_silent: bool = False
    _rng: np.random.Generator = field(default_factory=lambda: np.random.default_rng(0))

    def report_returnability(self, true_pos: np.ndarray) -> float | None:
        if self.is_silent:
            return None
        dist = float(np.linalg.norm(self.position - true_pos))
        r = max(0.0, 1.0 - dist / 10.0)
        if self.is_byzantine:
            return self._rng.uniform(0, 1)
        return r + float(self._rng.standard_normal() * 0.05)


class ByzantineFaultTolerantConsensus:
    """BFT consensus via trimmed mean (requires n > 3f)."""

    def __init__(self, n_robots: int, n_byzantine: int, seed: int = 42) -> None:
        if n_robots <= 3 * n_byzantine:
            raise ValueError(f"BFT requires n > 3f; got n={n_robots}, f={n_byzantine}")
        self.n_robots = n_robots
        self.n_byzantine = n_byzantine
        rng = np.random.default_rng(seed)
        positions = rng.uniform(-5, 5, (n_robots, 2)).astype(np.float32)
        self.agents = [
            SwarmAgent(
                agent_id=i,
                position=positions[i],
                is_byzantine=(i < n_byzantine),
                _rng=np.random.default_rng(seed + i),
            )
            for i in range(n_robots)
        ]

    def collect_votes(
        self,
        query_pos: np.ndarray,
        packet_loss_rate: float = 0.0,
        rng: np.random.Generator | None = None,
    ) -> list[float]:
        if rng is None:
            rng = np.random.default_rng(0)
        votes = []
        for agent in self.agents:
            if rng.random() < packet_loss_rate:
                continue
            v = agent.report_returnability(query_pos)
            if v is not None:
                votes.append(v)
        return votes

    def consensus(
        self,
        votes: list[float],
    ) -> tuple[float, int]:
        """Trimmed-mean consensus; returns (estimate, n_participants)."""
        if not votes:
            return 0.0, 0
        arr = np.sort(np.array(votes, dtype=np.float32))
        f = self.n_byzantine
        trim = min(f, len(arr) // 4)
        trimmed = arr[trim: len(arr) - trim] if trim > 0 else arr
        return float(trimmed.mean()), len(votes)

    def run_mission(
        self,
        waypoints: list[np.ndarray],
        packet_loss_rate: float = 0.0,
        rng: np.random.Generator | None = None,
    ) -> dict[str, Any]:
        if rng is None:
            rng = np.random.default_rng(42)
        estimates = []
        participants_total = 0
        messages = 0
        for wp in waypoints:
            votes = self.collect_votes(wp, packet_loss_rate, rng)
            est, n_part = self.consensus(votes)
            estimates.append(est)
            participants_total += n_part
            messages += n_part
        return {
            "estimates": estimates,
            "mean_consensus": float(np.mean(estimates)) if estimates else 0.0,
            "mean_participants": participants_total / max(1, len(waypoints)),
            "total_messages": messages,
        }
