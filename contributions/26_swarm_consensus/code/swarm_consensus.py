"""Swarm consensus navigation for DynNav Contribution 26.

Provides BFTConsensus, ConsensusResult, NavProposal, SwarmCoordinator, SwarmRobot.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np


@dataclass
class NavProposal:
    robot_id: int
    path: list[tuple[int, int]]
    cost: float
    confidence: float


@dataclass
class ConsensusResult:
    agreed_path: list[tuple[int, int]] | None
    consensus_cost: float
    n_participants: int
    method: str = "trimmed_mean_bft"

    def to_dict(self) -> dict:
        return {
            "agreed_path": self.agreed_path,
            "consensus_cost": self.consensus_cost,
            "n_participants": self.n_participants,
            "method": self.method,
        }


class BFTConsensus:
    """Byzantine-fault-tolerant consensus via trimmed mean cost."""

    def __init__(self, n_robots: int, f: int = 1) -> None:
        self.n_robots = n_robots
        self.f = min(f, (n_robots - 1) // 3)

    def reach_consensus(self, proposals: list[NavProposal]) -> ConsensusResult:
        if not proposals:
            return ConsensusResult(agreed_path=None, consensus_cost=float("inf"), n_participants=0)

        costs = sorted(p.cost for p in proposals)
        trim = self.f
        trimmed = costs[trim : len(costs) - trim] if trim < len(costs) // 2 else costs
        consensus_cost = float(np.mean(trimmed)) if trimmed else float(np.mean(costs))

        # Choose proposal whose cost is closest to consensus
        best = min(proposals, key=lambda p: abs(p.cost - consensus_cost))
        return ConsensusResult(
            agreed_path=best.path,
            consensus_cost=consensus_cost,
            n_participants=len(proposals),
        )


def _bfs_path(grid: np.ndarray, start: tuple[int, int], goal: tuple[int, int]) -> list[tuple[int, int]] | None:
    from collections import deque
    rows, cols = grid.shape
    if grid[start[0], start[1]] > 0 or grid[goal[0], goal[1]] > 0:
        return None
    q: deque[list[tuple[int, int]]] = deque([[start]])
    visited = {start}
    while q:
        path = q.popleft()
        cur = path[-1]
        if cur == goal:
            return path
        for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            nxt = (cur[0] + dr, cur[1] + dc)
            if 0 <= nxt[0] < rows and 0 <= nxt[1] < cols and nxt not in visited and grid[nxt[0], nxt[1]] == 0:
                visited.add(nxt)
                q.append(path + [nxt])
    return None


class SwarmRobot:
    """Individual robot that computes a navigation proposal."""

    def __init__(self, robot_id: int, faulty: bool = False, seed: int = 42) -> None:
        self.robot_id = robot_id
        self.faulty = faulty
        self.rng = np.random.default_rng(seed + robot_id)

    def compute_proposal(
        self,
        grid: np.ndarray,
        start: tuple[int, int],
        goal: tuple[int, int],
    ) -> NavProposal | None:
        path = _bfs_path(grid, start, goal)
        if path is None:
            return None
        cost = float(len(path))
        if self.faulty:
            cost += self.rng.uniform(10, 50)
        confidence = 0.9 if not self.faulty else self.rng.uniform(0.1, 0.5)
        return NavProposal(robot_id=self.robot_id, path=path, cost=cost, confidence=confidence)


class SwarmCoordinator:
    """Coordinates a swarm of robots to achieve BFT consensus on a path."""

    def __init__(self, n_robots: int, n_byzantine: int = 0, seed: int = 42) -> None:
        self.n_robots = n_robots
        self.n_byzantine = n_byzantine
        self.consensus = BFTConsensus(n_robots, f=n_byzantine)
        self.robots = [
            SwarmRobot(robot_id=i, faulty=(i < n_byzantine), seed=seed)
            for i in range(n_robots)
        ]
        self._last_result: ConsensusResult | None = None
        self._plans: list[ConsensusResult] = []

    def plan(
        self,
        grid: np.ndarray,
        start: tuple[int, int],
        goal: tuple[int, int],
    ) -> ConsensusResult:
        proposals = []
        for robot in self.robots:
            p = robot.compute_proposal(grid, start, goal)
            if p is not None:
                proposals.append(p)
        result = self.consensus.reach_consensus(proposals)
        self._last_result = result
        self._plans.append(result)
        return result

    def summary(self) -> dict[str, Any]:
        if not self._plans:
            return {}
        return {
            "n_plans": len(self._plans),
            "mean_cost": float(np.mean([p.consensus_cost for p in self._plans])),
            "mean_participants": float(np.mean([p.n_participants for p in self._plans])),
            "n_byzantine": self.n_byzantine,
        }
