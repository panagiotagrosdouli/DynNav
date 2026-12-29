"""Gaussian splatting map for DynNav Contribution 23."""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np


@dataclass
class GSMapConfig:
    voxel_size: float = 0.1
    max_gaussians: int = 5000
    alpha_min: float = 0.05
    uncertainty_scale: float = 1.0
    merge_radius: float = 0.15


@dataclass
class Gaussian3D:
    mu: np.ndarray
    cov: np.ndarray
    alpha: float
    color: np.ndarray
    id: int
    hit_count: int = 0
    uncertainty: float = 1.0

    def mahalanobis(self, point: np.ndarray) -> float:
        diff = point - self.mu
        try:
            inv_cov = np.linalg.inv(self.cov + np.eye(3) * 1e-6)
            return float(math.sqrt(diff @ inv_cov @ diff))
        except np.linalg.LinAlgError:
            return float(np.linalg.norm(diff))

    def occupancy_at(self, point: np.ndarray) -> float:
        d = self.mahalanobis(point)
        return float(self.alpha * math.exp(-0.5 * d * d))


class GaussianSplattingMap:
    """Incremental 3-D Gaussian splatting mapper."""

    def __init__(self, cfg: GSMapConfig | None = None) -> None:
        self.cfg = cfg or GSMapConfig()
        self.gaussians: list[Gaussian3D] = []
        self._next_id = 0
        self.rng = np.random.default_rng(23)

    def add_observation(
        self,
        points: np.ndarray,
        colors: np.ndarray | None = None,
        depth_uncertainty: float = 0.05,
    ) -> int:
        """Integrate a point cloud observation; return number of new Gaussians."""
        if colors is None:
            colors = np.ones((len(points), 3), dtype=np.float32) * 0.5

        added = 0
        for i, pt in enumerate(points):
            if len(self.gaussians) >= self.cfg.max_gaussians:
                break
            if not self._near_existing(pt):
                sigma = depth_uncertainty * (1.0 + 0.1 * self.rng.standard_normal())
                cov = np.eye(3) * max(sigma ** 2, 1e-4)
                g = Gaussian3D(
                    mu=pt.astype(np.float32),
                    cov=cov.astype(np.float32),
                    alpha=0.9,
                    color=colors[i].astype(np.float32),
                    id=self._next_id,
                    uncertainty=float(sigma),
                )
                self.gaussians.append(g)
                self._next_id += 1
                added += 1
            else:
                self._update_nearest(pt)
        return added

    def _near_existing(self, pt: np.ndarray) -> bool:
        for g in self.gaussians:
            if np.linalg.norm(g.mu - pt) < self.cfg.merge_radius:
                return True
        return False

    def _update_nearest(self, pt: np.ndarray) -> None:
        best = min(self.gaussians, key=lambda g: float(np.linalg.norm(g.mu - pt)))
        alpha = 0.1
        best.mu = (1 - alpha) * best.mu + alpha * pt.astype(np.float32)
        best.hit_count += 1
        best.alpha = min(1.0, best.alpha + 0.02)
        best.uncertainty = max(0.01, best.uncertainty * 0.95)

    def occupancy_grid_2d(self, resolution: float = 0.2, z_min: float = 0.0, z_max: float = 1.5) -> np.ndarray:
        """Project map onto 2D occupancy grid."""
        if not self.gaussians:
            return np.zeros((10, 10), dtype=np.float32)
        pts = np.array([g.mu for g in self.gaussians])
        mask = (pts[:, 2] >= z_min) & (pts[:, 2] <= z_max)
        pts2d = pts[mask, :2]
        if len(pts2d) == 0:
            return np.zeros((10, 10), dtype=np.float32)
        mn, mx = pts2d.min(0), pts2d.max(0)
        span = mx - mn + 1e-6
        rows = max(2, int(span[1] / resolution) + 1)
        cols = max(2, int(span[0] / resolution) + 1)
        grid = np.zeros((rows, cols), dtype=np.float32)
        for pt in pts2d:
            r = int((pt[1] - mn[1]) / resolution)
            c = int((pt[0] - mn[0]) / resolution)
            r = min(r, rows - 1)
            c = min(c, cols - 1)
            grid[r, c] = min(1.0, grid[r, c] + 0.3)
        return grid

    def frontier_cells(self, grid: np.ndarray, occ_thresh: float = 0.3) -> list[tuple[int, int]]:
        """Return (r, c) frontier cells at the boundary of occupied/free."""
        rows, cols = grid.shape
        frontiers = []
        for r in range(1, rows - 1):
            for c in range(1, cols - 1):
                if grid[r, c] > occ_thresh:
                    continue
                neighbors = [grid[r - 1, c], grid[r + 1, c], grid[r, c - 1], grid[r, c + 1]]
                if any(n > occ_thresh for n in neighbors):
                    frontiers.append((r, c))
        return frontiers

    def uncertainty_map(self) -> np.ndarray:
        return np.array([g.uncertainty for g in self.gaussians], dtype=np.float32)
