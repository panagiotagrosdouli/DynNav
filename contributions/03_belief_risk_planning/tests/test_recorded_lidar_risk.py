"""Engineering regressions only, not authentic observations."""
import importlib.util
import sys
from pathlib import Path

import numpy as np

from dynnav.mapping.occupancy_grid import OccupancyBeliefGrid, OccupancyGridMetadata

DIR = Path(__file__).resolve().parents[1] / "experiments"
sys.path.insert(0, str(DIR))
spec = importlib.util.spec_from_file_location("c03_recorded", DIR / "eval_recorded_lidar_risk.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def test_later_unknown_cells_are_not_counted_as_free():
    comparable = np.array([[True, False, True, True]])
    labels = np.array([[False, False, True, False]])
    a = m.path_observation([(0,0), (1,0), (2,0), (3,0)], comparable, labels)
    assert a == {
        "route_cells": 3, "later_observed_decisive_cells": 2,
        "later_occupied_cells": 1, "later_free_cells": 1,
        "later_unknown_or_ambiguous_cells": 1,
    }


def test_empty_maps_have_no_comparable_labels():
    metadata = OccupancyGridMetadata(4, 4, .2)
    a, b = OccupancyBeliefGrid(metadata), OccupancyBeliefGrid(metadata)
    _, _, report = m.later_labels(a, b)
    assert report["comparable_cells"] == 0
    assert report["brier_against_later_scan_labels"] is None
