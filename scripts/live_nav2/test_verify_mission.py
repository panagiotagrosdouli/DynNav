"""Synthetic report fixtures, not simulator evidence."""
import unittest
from verify_mission import verify

SHA = "a" * 40


def fixture(rid="C04"):
    hashes = {"map_sha256": "b" * 64, "map_geometry_sha256": "c" * 64}
    count = 2 if rid == "C04" else 1
    return {"id": rid, "passed": True, "physical_robot_trials": 0,
            "legs": [dict(hashes, leg=i, passed=True, status=4, error_code=0,
                          goal_map_xy=[0., 0.], final_map_xy=[.15, 0.],
                          final_error_m=.15, odom_displacement_m=.30) for i in range(count)],
            "planning_attempts": [dict(hashes, leg=i, native_path_validated=True) for i in range(count)]}


class VerifyMissionTest(unittest.TestCase):
    def test_valid_boundary_values(self):
        for rid in ("C01", "C03", "C04", "C07"):
            verify(fixture(rid), rid, SHA + "\n", SHA)

    def test_wrong_revision(self):
        with self.assertRaises(ValueError):
            verify(fixture(), "C04", "d" * 40, SHA)

    def test_missing_return_leg(self):
        report = fixture()
        report["legs"].pop()
        with self.assertRaises(ValueError):
            verify(report, "C04", SHA, SHA)

    def test_action_and_measurement_failures(self):
        for key, value in (("status", 6), ("error_code", 105), ("error_code", False),
                           ("final_error_m", .15001), ("final_error_m", -1),
                           ("odom_displacement_m", .29999), ("odom_displacement_m", float("inf")),
                           ("final_error_m", float("nan")), ("passed", 1)):
            with self.subTest(key=key, value=value):
                report = fixture()
                report["legs"][1][key] = value
                with self.assertRaises(ValueError):
                    verify(report, "C04", SHA, SHA)

    def test_native_path_and_map_provenance(self):
        for key, value in (("native_path_validated", False), ("map_sha256", "d" * 64), ("leg", 0)):
            report = fixture()
            report["planning_attempts"][1][key] = value
            with self.assertRaises(ValueError):
                verify(report, "C04", SHA, SHA)

    def test_failed_or_wrong_scope_report(self):
        for key, value in (("passed", False), ("failure", "aborted"), ("physical_robot_trials", 1), ("id", "C01")):
            report = fixture()
            report[key] = value
            with self.assertRaises(ValueError):
                verify(report, "C04", SHA, SHA)

    def test_leg_indices_are_strict_integers(self):
        for container in ("legs", "planning_attempts"):
            for index in (0, 1):
                for malformed in (bool(index), float(index)):
                    with self.subTest(container=container, index=index, malformed=malformed):
                        report = fixture()
                        report[container][index]["leg"] = malformed
                        with self.assertRaises(ValueError):
                            verify(report, "C04", SHA, SHA)

    def test_coordinate_error_consistency(self):
        for final, error in (([1., 0.], 0.), ([.10, 0.], .15),
                             ([.1500000001, 0.], .15)):
            with self.subTest(final=final, error=error):
                report = fixture()
                report["legs"][1].update(final_map_xy=final, final_error_m=error)
                with self.assertRaises(ValueError):
                    verify(report, "C04", SHA, SHA)
        report = fixture()
        report["legs"][1].update(goal_map_xy=[1., 2.], final_map_xy=[1.03, 2.04], final_error_m=.05)
        verify(report, "C04", SHA, SHA)

    def test_invalid_planar_coordinates(self):
        for key in ("goal_map_xy", "final_map_xy"):
            for bad in (None, [], [0.], [0., 0., 0.], [False, 0.], [float("nan"), 0.],
                        [float("inf"), 0.], [10**400, 0.], ["0", 0.], "00"):
                with self.subTest(key=key, bad=bad):
                    report = fixture()
                    report["legs"][0][key] = bad
                    with self.assertRaises(ValueError):
                        verify(report, "C04", SHA, SHA)
            report = fixture()
            del report["legs"][0][key]
            with self.assertRaises(ValueError):
                verify(report, "C04", SHA, SHA)

    def test_contradictory_planning_failure_marker(self):
        for value in ("native planner failed", "", None, False):
            with self.subTest(value=value):
                report = fixture()
                report["planning_attempts"][1]["planning_failure"] = value
                with self.assertRaises(ValueError):
                    verify(report, "C04", SHA, SHA)

    def test_invalid_record_type(self):
        for container in ("legs", "planning_attempts"):
            report = fixture()
            report[container][0] = None
            with self.assertRaises(ValueError):
                verify(report, "C04", SHA, SHA)
