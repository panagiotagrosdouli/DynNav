"""GS mapping quality evaluator for Contribution 23."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from gaussian_splatting_map import GSMapConfig, GaussianSplattingMap


@dataclass
class GsMappingResult:
    scenario: str
    occupancy_iou: float
    occupancy_precision: float
    occupancy_recall: float
    frontier_count: int
    n_gaussians: int
    mean_uncertainty: float

    def to_dict(self) -> dict:
        return {
            "scenario": self.scenario,
            "occupancy_iou": self.occupancy_iou,
            "occupancy_precision": self.occupancy_precision,
            "occupancy_recall": self.occupancy_recall,
            "frontier_count": self.frontier_count,
            "n_gaussians": self.n_gaussians,
            "mean_uncertainty": self.mean_uncertainty,
        }


def synthetic_room_points(n_frames: int, clutter: bool, seed: int = 23) -> list[np.ndarray]:
    rng = np.random.default_rng(seed)
    frames = []
    # Walls
    for _ in range(n_frames):
        pts = []
        # Four walls of a 6x6 room at z=0.5
        for x in np.linspace(-3, 3, 8):
            pts.append([x, -3.0, 0.5])
            pts.append([x, 3.0, 0.5])
        for y in np.linspace(-3, 3, 8):
            pts.append([-3.0, y, 0.5])
            pts.append([3.0, y, 0.5])
        # Floor scatter
        for _ in range(10):
            pts.append([rng.uniform(-2.5, 2.5), rng.uniform(-2.5, 2.5), 0.05])
        if clutter:
            for _ in range(6):
                cx, cy = rng.uniform(-2, 2), rng.uniform(-2, 2)
                for _ in range(5):
                    pts.append([cx + rng.uniform(-0.3, 0.3), cy + rng.uniform(-0.3, 0.3), rng.uniform(0.1, 1.0)])
        frames.append(np.array(pts, dtype=np.float32))
    return frames


def ground_truth_grid(clutter: bool, resolution: float = 0.2) -> np.ndarray:
    size = int(6.0 / resolution) + 1
    grid = np.zeros((size, size), dtype=np.float32)
    # Mark wall cells
    for i in range(size):
        grid[0, i] = 1.0
        grid[size - 1, i] = 1.0
        grid[i, 0] = 1.0
        grid[i, size - 1] = 1.0
    if clutter:
        rng = np.random.default_rng(42)
        for _ in range(6):
            r = rng.integers(2, size - 2)
            c = rng.integers(2, size - 2)
            for dr in range(-1, 2):
                for dc in range(-1, 2):
                    if 0 <= r + dr < size and 0 <= c + dc < size:
                        grid[r + dr, c + dc] = 1.0
    return grid


def occupancy_scores(
    pred: np.ndarray, gt: np.ndarray, thresh: float = 0.3
) -> tuple[float, float, float]:
    p = pred.flatten() > thresh
    g = gt.flatten() > 0.5
    tp = float(np.sum(p & g))
    fp = float(np.sum(p & ~g))
    fn = float(np.sum(~p & g))
    precision = tp / max(1, tp + fp)
    recall = tp / max(1, tp + fn)
    iou = tp / max(1, tp + fp + fn)
    return iou, precision, recall


def evaluate_gaussian_map(
    scenario: str,
    n_frames: int = 10,
    clutter: bool = False,
) -> GsMappingResult:
    frames = synthetic_room_points(n_frames, clutter)
    mapper = GaussianSplattingMap(GSMapConfig(voxel_size=0.1))
    for pts in frames:
        mapper.add_observation(pts)

    grid = mapper.occupancy_grid_2d(resolution=0.2)
    gt_grid = ground_truth_grid(clutter, resolution=0.2)

    # Pad/crop to same size
    gr, gc = gt_grid.shape
    pr, pc = grid.shape
    rows = min(gr, pr)
    cols = min(gc, pc)
    iou, precision, recall = occupancy_scores(grid[:rows, :cols], gt_grid[:rows, :cols])

    frontiers = mapper.frontier_cells(grid)
    unc = mapper.uncertainty_map()
    mean_unc = float(np.mean(unc)) if len(unc) > 0 else 0.0

    return GsMappingResult(
        scenario=scenario,
        occupancy_iou=iou,
        occupancy_precision=precision,
        occupancy_recall=recall,
        frontier_count=len(frontiers),
        n_gaussians=len(mapper.gaussians),
        mean_uncertainty=mean_unc,
    )
