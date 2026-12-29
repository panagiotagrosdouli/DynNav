"""Agent 07 regression controls for the C18 finite JSON receipt contract."""
import json
import unittest

import numpy as np
from bounded_sampled_shield import project_velocity

CFG = dict(radius=.4, dt=.2, max_axis_speed=.6, position_error=.03, obstacle_speed=.2)


class ShieldNumericDomain(unittest.TestCase):
    def test_extreme_commands_rejected(self):
        for desired, obstacles in (([1e200, 0], []), ([1e200, 1e200], [[1., 0.]]),
                                   ([1e308, 1e308], [[1., 0.]]), ([1e6, 0], [])):
            with self.subTest(desired=desired), np.errstate(all='raise'):
                with self.assertRaisesRegex(ValueError, 'numeric domain'):
                    project_velocity(desired, [0, 0], obstacles, **CFG)

    def test_extreme_geometry_and_scales_rejected(self):
        for position, obstacles, changes in (([1e200, 0], [], {}),
                                             ([0, 0], [[1e200, 0]], {}),
                                             ([0, 0], [], {'radius': 1e200}),
                                             ([0, 0], [], {'dt': 1e-200}),
                                             ([0, 0], [], {'max_axis_speed': 1e-200})):
            with self.subTest(changes=changes, position=position, obstacles=obstacles):
                with self.assertRaisesRegex(ValueError, 'numeric domain'):
                    project_velocity([0, 0], position, obstacles, **(CFG | changes))

    def test_ordinary_and_large_in_domain_receipts(self):
        for desired in ([1., 0.], [1e5, -1e5], [0., 0.]):
            with self.subTest(desired=desired):
                with np.errstate(all='raise'):
                    u, r = project_velocity(desired, [0, 0], [], **CFG)
                self.assertTrue(r['feasible'])
                self.assertFalse(r['actuation_authorized'])
                np.testing.assert_array_equal(u, np.clip(desired, -.6, .6))
                json.dumps(r, allow_nan=False)

    def test_negative_receipts_are_strict_json(self):
        for obstacles in ([[.1, 0]], [[.43, 0], [-.43, 0]]):
            u, r = project_velocity([0, 0], [0, 0], obstacles, **CFG)
            self.assertIsNone(u)
            self.assertFalse(r['feasible'])
            self.assertFalse(r['actuation_authorized'])
            json.dumps(r, allow_nan=False)


if __name__ == '__main__':
    unittest.main()
