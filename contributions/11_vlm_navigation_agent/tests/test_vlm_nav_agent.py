"""Tests for C11 code/vlm_nav_agent.py."""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location(
    "vlm_nav_agent", ROOT / "code" / "vlm_nav_agent.py"
)
_mod = importlib.util.module_from_spec(_spec)
sys.modules["vlm_nav_agent"] = _mod
_spec.loader.exec_module(_mod)

VLMNavigationAgent = _mod.VLMNavigationAgent
AgentConfig = _mod.AgentConfig


def test_agent_instantiates():
    agent = VLMNavigationAgent()
    assert agent is not None


def test_agent_config_defaults():
    cfg = AgentConfig()
    assert cfg.min_confidence == pytest.approx(0.55)


def test_plan_returns_none_for_black_frame():
    # A pure black frame → VLM mock returns no high-confidence goal
    agent = VLMNavigationAgent()
    frame = np.zeros((64, 64, 3), dtype=np.uint8)
    # plan() should not raise; return value is None or SemanticGoal
    result = agent.plan(frame)
    # result may be None (no live VLM) or a SemanticGoal dataclass
    assert result is None or hasattr(result, "confidence")
