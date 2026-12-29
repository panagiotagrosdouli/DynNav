"""C11 VLM Navigation Agent — code package.

Re-exports the top-level module symbols so that
``from contributions.11_vlm_navigation_agent.code import VLMNavigationPlanner``
and direct imports from this package both work.
"""

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from vlm_planner import (  # noqa: E402
    SemanticGoal,
    VLMNavigationPlanner,
    VLMPlannerConfig,
)
from vlm_goal_validator import (  # noqa: E402
    GoalDecision,
    GoalValidationReport,
    ValidationConfig,
    validate_vlm_goal,
)

__all__ = [
    "SemanticGoal",
    "VLMNavigationPlanner",
    "VLMPlannerConfig",
    "GoalDecision",
    "GoalValidationReport",
    "ValidationConfig",
    "validate_vlm_goal",
]
