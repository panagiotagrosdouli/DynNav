import numpy as np
import pytest
from dynnav.mapping import OccupancyBeliefGrid, OccupancyGridMetadata, PlanarLaserScan


@pytest.mark.parametrize("width", [True, 1.5, 0])
def test_invalid_dimensions(width):
    with pytest.raises(ValueError):
        OccupancyGridMetadata(width, 3, 1.0)


def test_incremental_decay():
    grid = OccupancyBeliefGrid(OccupancyGridMetadata(5, 3, 1.0))
    grid.update_scan((0.5, 0.5), 0.0, PlanarLaserScan((2.0,), 0.0, 0.1, 0.1, 4.0, 0.0))
    original = grid.log_odds.copy()
    grid.decay_dynamic_evidence(1.0, 1.0)
    grid.decay_dynamic_evidence(2.0, 1.0)
    np.testing.assert_allclose(grid.log_odds, original / 4)
    assert grid.decay_dynamic_evidence(2.0, 1.0) == 0


def test_extreme_outside_coordinate():
    grid = OccupancyBeliefGrid(OccupancyGridMetadata(3, 3, 0.01))
    assert grid.world_to_grid((1e308, 0.0)) is None
    assert not grid.in_bounds((0.5, 0))
