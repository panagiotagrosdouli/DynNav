"""Tests for C23 Gaussian Splatting Mapper."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from gaussian_splatting_map import Gaussian3D, GSMapConfig, GaussianSplattingMap
from gs_mapping_evaluator import (
    evaluate_gaussian_map,
    ground_truth_grid,
    occupancy_scores,
    synthetic_room_points,
)


def test_gaussian3d_mahalanobis():
    g = Gaussian3D(
        mu=np.zeros(3),
        cov=np.eye(3),
        alpha=0.8,
        color=np.array([0.5, 0.5, 0.5]),
        id=0,
    )
    dist = g.mahalanobis(np.array([1.0, 0.0, 0.0]))
    assert dist == pytest.approx(1.0, abs=1e-6)


def test_gaussian_map_add_frame():
    cfg = GSMapConfig(grid_h=32, grid_w=32)
    gmap = GaussianSplattingMap(cfg)
    pts = synthetic_room_points(seed=42, n_points=30)
    gmap.add_frame(pts)
    assert len(gmap.gaussians) > 0


def test_map_occupancy_grid_shape():
    cfg = GSMapConfig(grid_h=32, grid_w=32)
    gmap = GaussianSplattingMap(cfg)
    pts = synthetic_room_points(seed=1, n_points=50)
    gmap.add_frame(pts)
    grid = gmap.occupancy_grid()
    assert grid.shape == (32, 32)
    assert grid.min() >= 0.0 and grid.max() <= 1.0


def test_occupancy_scores_range():
    pred = np.random.default_rng(0).random((32, 32))
    truth = (np.random.default_rng(1).random((32, 32)) > 0.6).astype(float)
    prec, rec, iou = occupancy_scores(pred, truth, threshold=0.3)
    assert 0.0 <= prec <= 1.0
    assert 0.0 <= rec <= 1.0
    assert 0.0 <= iou <= 1.0


def test_evaluate_gaussian_map_returns_metrics():
    result = evaluate_gaussian_map("open_room", n_frames=5)
    assert result.precision >= 0.0
    assert result.recall >= 0.0
    assert result.iou >= 0.0


def test_ground_truth_grid_shape():
    cfg = GSMapConfig(grid_h=32, grid_w=32)
    gt = ground_truth_grid(cfg)
    assert gt.shape == (32, 32)


def test_map_frontier_detection():
    cfg = GSMapConfig(grid_h=32, grid_w=32)
    gmap = GaussianSplattingMap(cfg)
    pts = synthetic_room_points(seed=7, n_points=40)
    gmap.add_frame(pts)
    frontiers = gmap.detect_frontiers()
    assert isinstance(frontiers, list)
