import math

import pytest

from dynnav.mapping.occupancy_grid import (
    InverseSensorModel,
    OccupancyGridMetadata,
    PlanarLaserScan,
)


def test_mapping_metadata_rejects_non_numeric_geometry():
    with pytest.raises(ValueError):
        OccupancyGridMetadata(2, 2, "one")
    with pytest.raises(ValueError):
        OccupancyGridMetadata(2, 2, 1.0, frame_id="   ")


def test_sensor_model_rejects_boolean_probability():
    with pytest.raises(ValueError):
        InverseSensorModel(free_probability=True)


def test_scan_rejects_non_real_ranges():
    with pytest.raises(ValueError):
        PlanarLaserScan(("bad",), 0.0, 0.1, 0.1, 2.0, 1.0)
    scan = PlanarLaserScan((math.inf, math.nan), 0.0, 0.1, 0.1, 2.0, 1.0)
    assert len(scan.ranges) == 2
