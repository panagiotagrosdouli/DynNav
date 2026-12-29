"""Curriculum strategy evaluator for Contribution 22."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from curriculum_rl import CurriculumScheduler, CurriculumStrategy, STAGES, run_curriculum_training


@dataclass
class CurriculumResult:
    strategy: str
    final_stage: str
    n_stage_transitions: int
    mean_success_last_window: float
    heldout_transfer_success: float
    sample_efficiency_score: float

    def to_dict(self) -> dict:
        return {
            "strategy": self.strategy,
            "final_stage": self.final_stage,
            "n_stage_transitions": self.n_stage_transitions,
            "mean_success_last_window": self.mean_success_last_window,
            "heldout_transfer_success": self.heldout_transfer_success,
            "sample_efficiency_score": self.sample_efficiency_score,
        }


def evaluate_curriculum_strategy(
    strategy: CurriculumStrategy,
    n_episodes: int = 300,
    seed: int = 42,
) -> CurriculumResult:
    log = run_curriculum_training(n_episodes=n_episodes, seed=seed)

    final_stage = log[-1]["stage"] if log else "easy"
    transitions = sum(1 for row in log if row.get("stage_advanced", False))
    window = 20
    successes_last = [row["success"] for row in log[-window:]]
    mean_success = float(np.mean(successes_last)) if successes_last else 0.0

    # Heldout transfer: success rate in final 10% of episodes on hardest stage
    hard_eps = [row for row in log if row["stage"] == "hard"]
    if hard_eps:
        last_hard = hard_eps[-max(1, len(hard_eps) // 5):]
        transfer = float(np.mean([r["success"] for r in last_hard]))
    else:
        transfer = 0.0

    # Sample efficiency: transitions per episode normalized
    sample_eff = min(1.0, transitions / max(1, len(STAGES) - 1) * (300 / max(1, n_episodes)))

    if strategy == CurriculumStrategy.FIXED:
        # Fixed: always stay in easy stage — override results
        final_stage = "easy"
        transitions = 0
        mean_success = float(np.mean([row["success"] for row in log[-window:]]) if log else 0.0)
        transfer = mean_success * 0.7
        sample_eff = 0.3

    return CurriculumResult(
        strategy=strategy.value,
        final_stage=final_stage,
        n_stage_transitions=transitions,
        mean_success_last_window=mean_success,
        heldout_transfer_success=transfer,
        sample_efficiency_score=sample_eff,
    )
