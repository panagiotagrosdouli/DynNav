"""Synthetic map geometry tests, not live navigation results."""
import unittest
from types import SimpleNamespace as NS

from mission import Grid, localization_error


def grid(origin=0., blocked=False):
    data=[0]*100
    if blocked:
        data[5*10+5]=-1
    return NS(header=NS(frame_id="map"),
              info=NS(width=10,height=10,resolution=.1,
                      origin=NS(position=NS(x=origin,y=0.,z=0.),
                                orientation=NS(x=0.,y=0.,z=0.,w=1.))),
              data=data)


class GridDiagnostics(unittest.TestCase):
    def test_hash_distinguishes_geometry(self):
        a,b=Grid(grid()),Grid(grid(origin=1.))
        self.assertEqual(a.hash,b.hash)
        self.assertNotEqual(a.geometry_hash,b.geometry_hash)

    def test_clearance_diagnostics_match_gate(self):
        g=Grid(grid(),.25)
        d=g.describe((.55,.55))
        self.assertEqual(d["cell_xy"],[5,5])
        self.assertTrue(d["conservative_free"])
        self.assertEqual(d["occupancy"],0)
        self.assertGreater(d["center_clearance_m"],d["required_center_clearance_m"])
        blocked=Grid(grid(blocked=True),.25)
        d=blocked.describe((.55,.55))
        self.assertEqual(d["occupancy"],-1)
        self.assertFalse(d["conservative_free"])
        with self.assertRaises(RuntimeError):
            blocked.reachable((5,5))

    def test_outside_map_is_not_free(self):
        d=Grid(grid()).describe((-1.,0.))
        self.assertFalse(d["inside"])
        self.assertFalse(d["conservative_free"])
        self.assertIsNone(d["occupancy"])


class LocalizationError(unittest.TestCase):
    def test_error_is_relative_to_the_mission_start(self):
        self.assertAlmostEqual(localization_error((1., 1.), (0., 0., 0.), (1., 1.), (.12, .16, 2.)), .2)
        self.assertAlmostEqual(localization_error((1., 1.), (0., 0., 0.), (1.5, 1.), (.5, 0., 0.)), 0.)

    def test_missing_truth_is_reported_as_missing(self):
        self.assertIsNone(localization_error((0., 0.), None, (0., 0.), None))
