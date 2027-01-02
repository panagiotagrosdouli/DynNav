"""
Contribution 23: 3D Gaussian Splatting Mapper
===============================================
Builds an implicit 3D map from RGB(D) frames using Gaussian Splatting
principles. Each Gaussian represents a local scene element with:
    - position (μ ∈ R³)
    - covariance (Σ ∈ R³ˣ³) — shape and orientation
    - opacity (α ∈ [0,1])
    - colour (c ∈ R³)

The map supports:
    - Incremental update as new frames arrive
    - Uncertainty estimation from Gaussian density
    - Navigation-ready occupancy extraction (project Gaussians onto 2D grid)
    - Frontier detection for exploration planning

Research Question (RQ-3DGS): Does a Gaussian-Splatting-based 3D map
provide better uncertainty estimates for navigation than a 2D occupancy grid?

References:
    Kerbl et al. (2023) "3D Gaussian Splatting for Real-Time Novel View Synthesis"
    Matsuki et al. (2024) "Gaussian Splatting SLAM"
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

import numpy as np

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Gaussian primitive
# ---------------------------------------------------------------------------

@dataclass
class Gaussian3D:
    mu: np.ndarray           # (3,) position
    cov: np.ndarray          # (3,3) covariance
    alpha: float             # opacity [0,1]
    color: np.ndarray        # (3,) RGB [0,1]
    id: int = -1
    confidence: float = 1.0  # decreases if not reinforced by new frames
    hits: int = 1            # measured points merged into this Gaussian

    def mahalanobis(self, point: np.ndarray) -> float:
        """Mahalanobis distance from point to this Gaussian's centre."""
        diff = point - self.mu
        try:
            inv_cov = np.linalg.inv(self.cov + np.eye(3) * 1e-6)
            return float(np.sqrt(diff @ inv_cov @ diff))
        except np.linalg.LinAlgError:
            return float(np.linalg.norm(diff))

    def volume(self) -> float:
        """Approximate volume of the 3-sigma ellipsoid."""
        eigvals = np.linalg.eigvalsh(self.cov)
        return float((4 / 3) * np.pi * np.prod(np.sqrt(np.abs(eigvals)) * 3))

    def project_2d(self, axis: int = 2) -> tuple[np.ndarray, np.ndarray]:
        """Project onto a 2D plane by dropping one axis."""
        axes = [i for i in range(3) if i != axis]
        mu_2d = self.mu[axes]
        cov_2d = self.cov[np.ix_(axes, axes)]
        return mu_2d, cov_2d


# ---------------------------------------------------------------------------
# Gaussian Splatting Map
# ---------------------------------------------------------------------------

@dataclass
class GSMapConfig:
    merge_threshold: float = 0.3      # Mahalanobis dist for merging
    max_gaussians: int = 5000
    decay_rate: float = 0.995         # confidence decay per frame
    min_confidence: float = 0.1       # prune below this
    grid_resolution: float = 0.1      # metres per cell for 2D projection
    grid_size: tuple[int, int] = (100, 100)
    occupancy_alpha_threshold: float = 0.3


class GaussianSplattingMap:
    """
    Incremental 3D Gaussian Splatting map for robot navigation.
    Supports uncertainty-aware occupancy extraction for DynNav planners.
    """

    def __init__(self, config: GSMapConfig | None = None):
        self.cfg = config or GSMapConfig()
        self.gaussians: list[Gaussian3D] = []
        self._next_id = 0
        self.frame_count = 0

    # ------------------------------------------------------------------
    # Map update
    # ------------------------------------------------------------------

    def add_frame(self, points: np.ndarray,
                  colors: np.ndarray | None = None,
                  pose: np.ndarray | None = None) -> int:
        """
        Integrate a new point cloud frame into the Gaussian map.

        Parameters
        ----------
        points  : (N, 3) array of 3D points in camera frame
        colors  : (N, 3) RGB colours [0,1], optional
        pose    : (4, 4) camera-to-world transform, optional

        Returns number of new Gaussians added.
        """
        points = np.asarray(points, dtype=float)
        if points.ndim != 2 or points.shape[1] != 3 or not np.isfinite(points).all():
            raise ValueError("points must be a finite (N, 3) array")
        if colors is not None:
            colors = np.asarray(colors, dtype=float)
            if colors.shape != points.shape or not np.isfinite(colors).all():
                raise ValueError("colors must be finite and have shape (N, 3)")
        if pose is not None:
            pose = np.asarray(pose, dtype=float)
            if pose.shape != (4, 4) or not np.isfinite(pose).all():
                raise ValueError("pose must be a finite (4, 4) transform")
            R = pose[:3, :3]
            t = pose[:3, 3]
            points = (R @ points.T).T + t

        if colors is None:
            colors = np.ones((len(points), 3)) * 0.5

        self.frame_count += 1
        self._decay_confidence()
        n_added = 0

        for pt, col in zip(points, colors, strict=False):
            merged = self._try_merge(pt)
            if not merged:
                if len(self.gaussians) < self.cfg.max_gaussians:
                    self._add_gaussian(pt, col)
                    n_added += 1

        self._prune()
        logger.debug("Frame %d: +%d Gaussians, total=%d",
                     self.frame_count, n_added, len(self.gaussians))
        return n_added

    def _add_gaussian(self, point: np.ndarray,
                      color: np.ndarray) -> Gaussian3D:
        g = Gaussian3D(
            mu=point.copy(),
            cov=np.eye(3) * 0.01,
            alpha=0.8,
            color=np.clip(color, 0, 1),
            id=self._next_id,
        )
        self._next_id += 1
        self.gaussians.append(g)
        return g

    def _try_merge(self, point: np.ndarray) -> bool:
        """
        If a nearby Gaussian exists, update it (EKF-style) instead of
        adding a new one. Returns True if merged.
        """
        for g in self.gaussians:
            if g.mahalanobis(point) < self.cfg.merge_threshold:
                # Kalman-style update: shift mean toward new point
                alpha = 0.1
                old_mu = g.mu.copy()
                delta = point - old_mu
                g.mu = old_mu + alpha * delta
                # Covariance of the old Gaussian (weight 1 - alpha) mixed with the point (weight alpha).
                g.cov = (1 - alpha) * (g.cov + alpha * np.outer(delta, delta))
                g.confidence = min(1.0, g.confidence + 0.05)
                g.hits += 1
                return True
        return False

    def _decay_confidence(self):
        for g in self.gaussians:
            g.confidence *= self.cfg.decay_rate

    def _prune(self):
        before = len(self.gaussians)
        self.gaussians = [g for g in self.gaussians
                          if g.confidence >= self.cfg.min_confidence]
        pruned = before - len(self.gaussians)
        if pruned > 0:
            logger.debug("Pruned %d low-confidence Gaussians", pruned)

    # ------------------------------------------------------------------
    # Occupancy extraction (2D projection for DynNav planner)
    # ------------------------------------------------------------------

    def to_occupancy_grid(self, z_min: float = 0.1,
                           z_max: float = 2.0) -> np.ndarray:
        """
        Project Gaussians onto a 2D occupancy grid.
        Returns (H, W) float array in [0, 1].
        """
        H, W = self.cfg.grid_size
        grid = np.zeros((H, W))
        res = self.cfg.grid_resolution

        for g in self.gaussians:
            if not (z_min <= g.mu[2] <= z_max):
                continue
            if g.alpha < self.cfg.occupancy_alpha_threshold:
                continue

            cx = int(np.floor(g.mu[0] / res)) + W // 2
            cy = int(np.floor(g.mu[1] / res)) + H // 2
            if not (0 <= cx < W and 0 <= cy < H):
                continue

            # Spread Gaussian influence over nearby cells
            sigma = max(1, int(np.sqrt(g.cov[0, 0] + g.cov[1, 1]) / res))
            for dx in range(-sigma, sigma + 1):
                for dy in range(-sigma, sigma + 1):
                    nx, ny = cx + dx, cy + dy
                    if 0 <= nx < W and 0 <= ny < H:
                        dist = np.sqrt(dx ** 2 + dy ** 2)
                        contribution = g.alpha * np.exp(-0.5 * (dist / (sigma + 1e-8)) ** 2)
                        grid[ny, nx] = min(1.0, grid[ny, nx] + contribution)

        return grid

    def occupied_cells(self, min_hits: int = 2, reach: float = 1.5,
                       z_min: float = 0.1, z_max: float = 2.0) -> np.ndarray:
        """
        Cells that the Gaussians cover, as an (H, W) array of bool.

        A Gaussian counts only when at least ``min_hits`` points support it, so
        a single wrong depth reading is no obstacle. It covers the cells whose
        centre is within ``reach`` standard deviations along its own axes.
        """
        H, W = self.cfg.grid_size
        res = self.cfg.grid_resolution
        cells = np.zeros((H, W), dtype=bool)
        for g in self.gaussians:
            if g.hits < min_hits or not (z_min <= g.mu[2] <= z_max):
                continue
            mean, cov = g.project_2d()
            inverse = np.linalg.inv(cov + np.eye(2) * (0.25 * res) ** 2)
            span = reach * np.sqrt(np.diag(cov)) + res
            first = np.maximum(np.floor((mean - span) / res).astype(int) + [W // 2, H // 2], 0)
            last = np.minimum(np.floor((mean + span) / res).astype(int) + [W // 2, H // 2], [W - 1, H - 1])
            if (first > last).any():
                continue
            xs = (np.arange(first[0], last[0] + 1) - W // 2 + 0.5) * res - mean[0]
            ys = (np.arange(first[1], last[1] + 1) - H // 2 + 0.5) * res - mean[1]
            dx, dy = np.meshgrid(xs, ys)
            far = inverse[0, 0] * dx**2 + 2 * inverse[0, 1] * dx * dy + inverse[1, 1] * dy**2
            cells[first[1]:last[1] + 1, first[0]:last[0] + 1] |= far <= reach**2
            row, column = (int(np.floor(mean[k] / res)) + n // 2 for k, n in ((1, H), (0, W)))
            if 0 <= row < H and 0 <= column < W:
                cells[row, column] = True
        return cells

    def uncertainty_map(self) -> np.ndarray:
        """
        Per-cell uncertainty: regions with few/low-confidence Gaussians
        are high uncertainty. Returns (H, W) in [0, 1].
        """
        occ = self.to_occupancy_grid()
        conf_grid = np.zeros_like(occ)

        H, W = self.cfg.grid_size
        res = self.cfg.grid_resolution

        for g in self.gaussians:
            cx = int(np.floor(g.mu[0] / res)) + W // 2
            cy = int(np.floor(g.mu[1] / res)) + H // 2
            if 0 <= cx < W and 0 <= cy < H:
                conf_grid[cy, cx] = max(conf_grid[cy, cx], g.confidence)

        # Uncertainty = 1 - confidence (unknown areas = high uncertainty)
        uncertainty = 1.0 - np.clip(conf_grid, 0, 1)
        return uncertainty

    def frontier_cells(self, uncertainty_threshold: float = 0.7
                        ) -> list[tuple[int, int]]:
        """
        Frontier detection: cells at the boundary of known/unknown space.
        Returns list of (row, col) frontier cell indices.
        """
        unc = self.uncertainty_map()
        occ = self.to_occupancy_grid()
        H, W = self.cfg.grid_size
        frontiers = []

        for r in range(1, H - 1):
            for c in range(1, W - 1):
                if occ[r, c] > 0.1:
                    continue   # occupied — not a frontier
                neighbours_unc = [
                    unc[r + dr, c + dc]
                    for dr, dc in [(-1,0),(1,0),(0,-1),(0,1)]
                ]
                if any(u > uncertainty_threshold for u in neighbours_unc):
                    frontiers.append((r, c))

        return frontiers

    def stats(self) -> dict:
        if not self.gaussians:
            return {"n_gaussians": 0}
        alphas = [g.alpha for g in self.gaussians]
        confs = [g.confidence for g in self.gaussians]
        return {
            "n_gaussians": len(self.gaussians),
            "mean_alpha": round(float(np.mean(alphas)), 3),
            "mean_confidence": round(float(np.mean(confs)), 3),
            "frames_integrated": self.frame_count,
        }
