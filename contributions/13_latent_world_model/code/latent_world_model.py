"""Latent World Model — C13 code module.

Convenience wrapper exposing RSSM, WorldModelPlanner and rollout audit
utilities from the code/ subpackage.

All heavy logic lives in the root-level latent_world_model.py and
rollout_auditor.py modules.
"""
from __future__ import annotations

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from latent_world_model import (  # noqa: E402  # re-export
    RSSM,
    RSSMConfig,
    WorldModelPlanner,
)
from rollout_auditor import (  # noqa: E402  # re-export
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
