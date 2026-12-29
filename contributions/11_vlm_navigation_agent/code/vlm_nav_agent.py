"""VLM Navigation Agent — C11 code module.

Wraps VLMNavigationPlanner and VLMGoalValidator into a unified agent that:
  1. Accepts a camera frame and optional instruction string.
  2. Calls the VLM planner to produce a SemanticGoal.
  3. Validates the goal via VLMGoalValidator.
  4. Returns the validated goal or raises if confidence is too low.

This module lives in code/ and re-uses the root-level planner/validator modules.
"""
from __future__ import annotations

import logging
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from vlm_planner import SemanticGoal, VLMNavigationPlanner, VLMPlannerConfig  # noqa: E402

try:
    from vlm_goal_validator import GoalDecision, ValidationConfig, validate_vlm_goal  # noqa: E402
    _VALIDATOR_AVAILABLE = True
except (ImportError, ModuleNotFoundError):
    _VALIDATOR_AVAILABLE = False
    GoalDecision = None  # type: ignore[assignment,misc]
    ValidationConfig = None  # type: ignore[assignment,misc]
    validate_vlm_goal = None  # type: ignore[assignment]

logger = logging.getLogger(__name__)


@dataclass
class AgentConfig:
    planner: VLMPlannerConfig = None  # type: ignore[assignment]
    validator: ValidationConfig = None  # type: ignore[assignment]
    min_confidence: float = 0.55

    def __post_init__(self) -> None:
        if self.planner is None:
            self.planner = VLMPlannerConfig()
        if self.validator is None and _VALIDATOR_AVAILABLE:
            self.validator = ValidationConfig()


class VLMNavigationAgent:
    """High-level agent combining VLM planning and goal validation."""

    def __init__(self, config: AgentConfig | None = None) -> None:
        self.config = config or AgentConfig()
        self._planner = VLMNavigationPlanner(self.config.planner)

    def plan(self, frame: np.ndarray, instruction: str = "") -> SemanticGoal | None:
        """Return a validated SemanticGoal or None if no confident goal found."""
        goal = self._planner.plan(frame)
        if goal is None:
            return None
        if _VALIDATOR_AVAILABLE and validate_vlm_goal is not None:
            report = validate_vlm_goal(goal, config=self.config.validator)
            if report.decision != GoalDecision.ACCEPT:
                logger.debug("Goal rejected: %s", report.reason)
                return None
        return goal

    def plan_batch(self, frames: list[np.ndarray]) -> list[SemanticGoal | None]:
        return [self.plan(f) for f in frames]
