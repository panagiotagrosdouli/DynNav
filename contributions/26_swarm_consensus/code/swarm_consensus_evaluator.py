"""Swarm consensus evaluator for Contribution 26."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np

from swarm_consensus import BFTConsensus, NavProposal, SwarmCoordinator, SwarmRobot


@dataclass
class SwarmConsensusResult:
    scenario: str
    n_robots: int
    n_byzantine: int
    participants: int
    consensus_accuracy: float
    mission_success: bool
    consensus_method: str
    n_messages: int
    detection_recall: float

    def to_dict(self) -> dict:
        return {
            "scenario": self.scenario,
            "n_robots": self.n_robots,
            "n_byzantine": self.n_byzantine,
            "participants": self.participants,
            "consensus_accuracy": self.consensus_accuracy,
            "mission_success": self.mission_success,
            "consensus_method": self.consensus_method,
            "n_messages": self.n_messages,
            "detection_recall": self.detection_recall,
        }


def benchmark_cases() -> list[dict[str, Any]]:
    return [
        {"scenario": "nominal_5",   "n_robots": 5,  "n_byzantine": 0, "fault_type": "none",         "packet_loss_rate": 0.0},
        {"scenario": "byz_1of5",    "n_robots": 5,  "n_byzantine": 1, "fault_type": "byzantine",    "packet_loss_rate": 0.0},
        {"scenario": "byz_1of7",    "n_robots": 7,  "n_byzantine": 1, "fault_type": "byzantine",    "packet_loss_rate": 0.0},
        {"scenario": "silent_2of9", "n_robots": 9,  "n_byzantine": 0, "fault_type": "silent",       "packet_loss_rate": 0.0},
        {"scenario": "loss_30pct",  "n_robots": 7,  "n_byzantine": 0, "fault_type": "packet_loss",  "packet_loss_rate": 0.3},
    ]


def evaluate_swarm_consensus_case(
    scenario: str,
    n_robots: int,
    n_byzantine: int,
    fault_type: str,
    packet_loss_rate: float,
    seed: int = 42,
) -> SwarmConsensusResult:
    rng = np.random.default_rng(seed)
    grid = np.zeros((20, 20), dtype=float)
    start, goal = (0, 0), (19, 19)

    coordinator = SwarmCoordinator(n_robots=n_robots, n_byzantine=n_byzantine, seed=seed)

    # Apply silent faults
    if fault_type == "silent":
        n_silent = min(2, n_robots // 4)
        for i in range(n_byzantine, n_byzantine + n_silent):
            if i < len(coordinator.robots):
                coordinator.robots[i].faulty = True

    # Apply packet loss by randomly removing robots
    active_robots = coordinator.robots[:]
    if packet_loss_rate > 0:
        active_robots = [r for r in coordinator.robots if rng.random() > packet_loss_rate]
        if not active_robots:
            active_robots = coordinator.robots[:1]

    proposals = []
    for robot in active_robots:
        p = robot.compute_proposal(grid, start, goal)
        if p is not None:
            proposals.append(p)

    result = coordinator.consensus.reach_consensus(proposals)

    # Accuracy: agreed path length vs. optimal (Manhattan distance)
    optimal = abs(goal[0] - start[0]) + abs(goal[1] - start[1]) + 1
    if result.agreed_path:
        actual_len = len(result.agreed_path)
        accuracy = max(0.0, 1.0 - abs(actual_len - optimal) / max(1, optimal))
    else:
        accuracy = 0.0

    # Detection recall for byzantine agents
    detection_recall = 1.0
    if n_byzantine > 0 and proposals:
        consensus_cost = result.consensus_cost
        detected = sum(1 for p in proposals if p.robot_id < n_byzantine and abs(p.cost - consensus_cost) > 5.0)
        detection_recall = detected / n_byzantine

    success = accuracy > 0.5 and result.agreed_path is not None

    return SwarmConsensusResult(
        scenario=scenario,
        n_robots=n_robots,
        n_byzantine=n_byzantine,
        participants=result.n_participants,
        consensus_accuracy=accuracy,
        mission_success=success,
        consensus_method=result.method,
        n_messages=result.n_participants,
        detection_recall=detection_recall,
    )


def summarize_swarm_results(results: list[SwarmConsensusResult]) -> dict[str, float]:
    return {
        "mission_success_rate": float(np.mean([r.mission_success for r in results])),
        "mean_consensus_accuracy": float(np.mean([r.consensus_accuracy for r in results])),
        "mean_detection_recall": float(np.mean([r.detection_recall for r in results])),
        "mean_messages": float(np.mean([r.n_messages for r in results])),
    }
