"""C13 Latent World Model — code package."""

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from latent_world_model import (  # noqa: E402
    RSSM,
    RSSMConfig,
    WorldModelPlanner,
)
from rollout_auditor import (  # noqa: E402
    RolloutAuditConfig,
    RolloutAuditRow,
    action_effort,
    audit_rollouts,
    discounted_return,
    recoverability_proxy_from_latent,
)

__all__ = [
    "RSSM",
    "RSSMConfig",
    "WorldModelPlanner",
    "RolloutAuditConfig",
    "RolloutAuditRow",
    "action_effort",
    "audit_rollouts",
    "discounted_return",
    "recoverability_proxy_from_latent",
]
