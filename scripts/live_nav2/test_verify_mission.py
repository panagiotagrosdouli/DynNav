"""Synthetic report fixtures, not simulator evidence."""
import unittest
from verify_mission import verify

SHA = "a" * 40


def fixture(rid="C04"):
    hashes = {"map_sha256": "b" * 64, "map_geometry_sha256": "c" * 64}
    count = 2 if rid == "C04" else 1
    return {"id": rid, "passed": True, "physical_robot_trials": 0,
            "legs": [dict(hashes, leg=i, passed=True, status=4, error_code=0,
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
