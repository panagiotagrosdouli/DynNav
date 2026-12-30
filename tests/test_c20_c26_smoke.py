"""Smoke tests for C20-C26 and C07 contributions — import and instantiate only."""
import importlib
import sys
from pathlib import Path

import numpy as np
import pytest


def _import(module: str):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    return importlib.import_module(module)


def test_c07_nbv_frontier_explorer_importable():
    # 07_nbv_exploration/code/ is a sub-package
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "contributions/07_nbv_exploration/code"))
    m = _import("frontier_explorer")
    assert hasattr(m, "__file__")


def test_c07_frontier_clusters_use_all_four_neighbours():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "contributions/07_nbv_exploration/code"))
    clusters = _import("frontier_explorer").connected_components(
        np.array([[1, 1, 1, 0], [0, 0, 1, 0], [1, 0, 0, 1]], dtype=bool)
    )
    assert sorted(map(sorted, clusters)) == [[(0, 0), (0, 1), (0, 2), (1, 2)], [(2, 0)], [(2, 3)]]


def test_c20_multimodal_failure_explainer_importable():
    sys.path.insert(
        0,
        str(
            Path(__file__).resolve().parents[1]
            / "contributions/20_multimodal_failure_explainer"
        ),
    )
    m = _import("multimodal_failure_explainer")
    assert hasattr(m, "__file__")


def test_c20_failure_report_evaluator_importable():
    # evaluator uses bare 'from multimodal_failure_explainer import …' — needs contrib on path
    sys.path.insert(
        0,
        str(
            Path(__file__).resolve().parents[1]
            / "contributions/20_multimodal_failure_explainer"
        ),
    )
    m = _import("failure_report_evaluator")
    assert hasattr(m, "__file__")


def test_c23_gaussian_splatting_map_importable():
    m = _import("contributions.23_gaussian_splatting_mapper.gaussian_splatting_map")
    assert hasattr(m, "__file__")


def test_c24_nerf_uncertainty_importable():
    m = _import("contributions.24_nerf_uncertainty.nerf_uncertainty")
    assert hasattr(m, "__file__")


def test_c25_adversarial_attacks_importable():
    m = _import("contributions.25_adversarial_attack_simulator.adversarial_attacks")
    assert hasattr(m, "__file__")


def test_c26_swarm_consensus_importable():
    m = _import("contributions.26_swarm_consensus.swarm_consensus")
    assert hasattr(m, "__file__")


def test_modules_all_importable():
    for name in [
        "modules.costmap_monitor",
        "modules.coverage_clustering",
        "modules.drl_planner",
        "modules.graph_planning",
        "modules.nce_monitor",
        "modules.priority_mapping",
        "modules.vla",
        "modules.vo_fusion",
        "modules.vo_uncertainty",
    ]:
        m = _import(name)
        assert hasattr(m, "__file__"), f"{name} has no __file__"
