"""Swarm consensus evaluator for Contribution 26."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np

from swarm_consensus import ByzantineFaultTolerantConsensus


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

    # Apply silent faults by marking extra agents silent
    n_silent = 0
    if fault_type == "silent":
        n_silent = min(2, n_robots // 4)

    bft = ByzantineFaultTolerantConsensus(n_robots, n_byzantine, seed=seed)

    # Mark silent agents
    for i in range(n_byzantine, n_byzantine + n_silent):
        if i < len(bft.agents):
            bft.agents[i].is_silent = True

    waypoints = [rng.uniform(-3, 3, 2).astype(np.float32) for _ in range(5)]
    result = bft.run_mission(waypoints, packet_loss_rate=packet_loss_rate, rng=rng)

    # Ground truth: true returnability decreases with distance
    gt_estimates = [max(0.0, 1.0 - float(np.linalg.norm(wp)) / 10.0) for wp in waypoints]
    estimates = result["estimates"]
    if estimates and gt_estimates:
        accuracy = 1.0 - float(np.mean(np.abs(np.array(estimates) - np.array(gt_estimates))))
        accuracy = max(0.0, accuracy)
    else:
        accuracy = 0.0

    # Detection recall: how many byzantine agents would have been caught
    detected_byzantine = 0
    if n_byzantine > 0:
        # Simple: if consensus differs from byzantine report by >0.3, detected
        for agent in bft.agents[:n_byzantine]:
            report = agent.report_returnability(waypoints[0])
            if report is not None and abs(report - estimates[0]) > 0.3:
                detected_byzantine += 1
    detection_recall = detected_byzantine / max(1, n_byzantine) if n_byzantine > 0 else 1.0

    success = accuracy > 0.5 and len(estimates) == len(waypoints)

    return SwarmConsensusResult(
        scenario=scenario,
        n_robots=n_robots,
        n_byzantine=n_byzantine,
        participants=int(result["mean_participants"]),
        consensus_accuracy=accuracy,
        mission_success=success,
        consensus_method="trimmed_mean_bft",
        n_messages=result["total_messages"],
        detection_recall=detection_recall,
    )


def summarize_swarm_results(results: list[SwarmConsensusResult]) -> dict[str, float]:
    return {
        "mission_success_rate": float(np.mean([r.mission_success for r in results])),
        "mean_consensus_accuracy": float(np.mean([r.consensus_accuracy for r in results])),
        "mean_detection_recall": float(np.mean([r.detection_recall for r in results])),
        "mean_messages": float(np.mean([r.n_messages for r in results])),
    }
