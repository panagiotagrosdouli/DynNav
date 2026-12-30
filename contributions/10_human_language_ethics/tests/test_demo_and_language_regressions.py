"""Regressions for the C10 language policy and sampling-planner demo."""

import importlib.util
import random
import subprocess
import sys
from pathlib import Path

import pytest

BASE = Path(__file__).resolve().parents[1]


def load(relative, name):
    spec = importlib.util.spec_from_file_location(name, BASE / relative)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize(
    ("message", "factor"),
    [
        ("Εκεί έχει πολύ κόσμο στο διάδρομο", "crowding / many people"),
        ("Εχει πολυς κοσμος", "crowding / many people"),
        ("Πρόσεχε τους ηλικιωμένους", "elderly people present"),
    ],
)
def test_inflected_greek_hazards_raise_risk(message, factor):
    policy = load("code/language_safety_policy.py", "c10_language_policy").LanguageSafetyPolicy()
    decision = policy.evaluate(message)
    assert factor in decision.factors
    assert decision.risk_scale > 1.0


@pytest.mark.parametrize("planner", ["rrt_star", "informed_rrt_star"])
def test_rrt_star_returns_an_acyclic_connected_path(planner, monkeypatch):
    pytest.importorskip("matplotlib")
    monkeypatch.setenv("MPLBACKEND", "Agg")
    demo = load("demos/informed_rrt_star_demo.py", "c10_rrt_demo")
    random.seed(4)
    grid, start, goal = demo.make_grid(), (10, 10), (90, 90)
    path, history = getattr(demo, planner)(grid, start, goal, max_iters=1500)
    assert path is not None and path[0] == start and path[-1] == goal
    assert len(path) == len(set(path))
    assert all(demo.collision_free(a, b, grid) for a, b in zip(path, path[1:], strict=False))
    assert history == sorted(history, reverse=True)


@pytest.mark.parametrize("script", ["code/language_safety_demo.py", "demos/self_healing_demo.py"])
def test_policy_demos_match_current_api(script, tmp_path):
    result = subprocess.run([sys.executable, str(BASE / script)], cwd=tmp_path, capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stderr
