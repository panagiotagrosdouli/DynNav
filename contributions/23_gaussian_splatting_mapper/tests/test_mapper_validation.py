import unittest
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from gaussian_splatting_map import GSMapConfig, GaussianSplattingMap


class GaussianMapValidationTests(unittest.TestCase):
    def test_merge_gives_the_covariance_of_the_mixture(self):
        mapper = GaussianSplattingMap(GSMapConfig(merge_threshold=2.0))
        mapper.add_frame(np.zeros((1, 3)))
        mapper.add_frame(np.asarray([[0.1, 0.0, 0.0]]))
        # Old: mean 0, variance 0.01, weight 0.9. New point: 0.1, weight 0.1.
        self.assertAlmostEqual(mapper.gaussians[0].mu[0], 0.01)
        self.assertAlmostEqual(mapper.gaussians[0].cov[0, 0], 0.9 * 0.01 + 0.1 * 0.1**2 - 0.01**2)

    def test_negative_positions_fall_into_their_own_cell(self):
        mapper = GaussianSplattingMap(GSMapConfig(grid_resolution=0.1, grid_size=(10, 10)))
        mapper.add_frame(np.asarray([[-0.05, 0.05, 0.5]]))
        self.assertEqual(np.unravel_index(mapper.to_occupancy_grid().argmax(), (10, 10)), (5, 4))

    def test_obstacles_need_support_and_follow_the_shape(self):
        mapper = GaussianSplattingMap(GSMapConfig(grid_resolution=0.1, grid_size=(40, 40), merge_threshold=1.5))
        wall = np.column_stack([np.full(40, 1.0), np.linspace(-1, 1, 40), np.full(40, 0.5)])
        mapper.add_frame(np.vstack([wall, wall, [[-1.0, -1.0, 0.5]]]))
        cells = mapper.occupied_cells()
        self.assertFalse(cells[:, :20].any())  # the single stray point is no obstacle
        self.assertTrue(cells[11:30, 28:32].any(1).all())  # the wall has no holes
        self.assertFalse(cells[:, 34:].any())

    def test_rejects_mismatched_colors_and_invalid_pose(self):
        mapper = GaussianSplattingMap()
        with self.assertRaisesRegex(ValueError, "colors"):
            mapper.add_frame(np.zeros((2, 3)), colors=np.zeros((1, 3)))
        with self.assertRaisesRegex(ValueError, "pose"):
            mapper.add_frame(np.zeros((1, 3)), pose=np.eye(3))


if __name__ == "__main__":
    unittest.main()
