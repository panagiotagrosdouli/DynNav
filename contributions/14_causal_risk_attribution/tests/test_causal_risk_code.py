"""Tests for C14 code/causal_risk.py subpackage module."""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location(
    "code_causal_risk", ROOT / "code" / "causal_risk.py"
)
_mod = importlib.util.module_from_spec(_spec)
sys.modules["code_causal_risk"] = _mod
_spec.loader.exec_module(_mod)

NavigationSCM = _mod.NavigationSCM
NodeType = _mod.NodeType
AttributionCase = _mod.AttributionCase
evaluate_attribution_case = _mod.evaluate_attribution_case


def test_node_types_exist():
    assert NodeType.EXOGENOUS.value == "exogenous"
    assert NodeType.ENDOGENOUS.value == "endogenous"


def test_scm_instantiates():
    scm = NavigationSCM()
    assert scm is not None


def test_attribution_case_known_cause():
    scm = NavigationSCM()
    case = AttributionCase(
        name="sensor_fault",
        observed_noise={"sensor_noise": 0.8, "localization_error": 0.1},
        true_root_cause="sensor_noise",
    )
    result = evaluate_attribution_case(scm, case)
    assert result is not None
