"""Synthetic report fixtures, not simulator evidence."""
import hashlib
import json
import unittest

from verify_mission import verify

SHA = "a" * 40


def geometry():
    return dict(frame="map", shape=[102, 111], resolution_m=.05,
                origin_xyz=[-1., -2., 0.], origin_quaternion=[0., 0., 0., 1.],
                yaw_rad=0.)


def digest(value):
    # Same serialization as mission.py's Grid geometry hash.
    return hashlib.sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


def fixture(rid="C04"):
    hashes = {"map_sha256": "b" * 64, "map_geometry_sha256": digest(geometry())}
    count = 2 if rid == "C04" else 1
    home = [0., 0.]
    starts = [home, [.6, .15]]
    goals = [[.6, 0.], home]
    finals = [[.6, .15], [.15, 0.]]
    return {"id": rid, "passed": True, "physical_robot_trials": 0,
            "legs": [dict(hashes, leg=i, passed=True, status=4, error_code=0,
                          start_map_xy=starts[i][:], goal_map_xy=goals[i][:],
                          points=[starts[i][:], goals[i][:]], final_map_xy=finals[i][:],
                          map_resolution_m=.05, final_error_m=.15,
                          odom_displacement_m=.30) for i in range(count)],
            "planning_attempts": [dict(hashes, leg=i, native_path_validated=True,
                                       geometry=geometry(),
                                       start={"map_xy": starts[i][:]}, home={"map_xy": home[:]},
                                       target={"map_xy": home[:]} if i else None)
                                  for i in range(count)]}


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
        report = fixture("C01")
        report["legs"][0].update(goal_map_xy=[1., 2.], final_map_xy=[1.03, 2.04],
                                 points=[[0., 0.], [1., 2.]], final_error_m=.05)
        verify(report, "C01", SHA, SHA)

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

    def test_missing_empty_or_malformed_controller_path(self):
        for malformed in (None, [], [[0., 0.]], [[0., 0.], [.6, float("nan")]],
                          [[0., 0.], [False, 0.]], [[0., 0.], [0., 0.]],
                          [[0., 0.], [10**400, 0.]], [[0., 0.], [.6, 0.], [.6, 0.]]):
            with self.subTest(malformed=malformed):
                report = fixture("C01")
                report["legs"][0]["points"] = malformed
                with self.assertRaises(ValueError):
                    verify(report, "C01", SHA, SHA)
        report = fixture("C01")
        del report["legs"][0]["points"]
        with self.assertRaises(ValueError):
            verify(report, "C01", SHA, SHA)

    def test_conflicting_path_endpoint_or_start(self):
        for points in ([[0., 0.], [3., 1.]], [[3., 1.], [.6, 0.]]):
            with self.subTest(points=points):
                report = fixture("C01")
                report["legs"][0]["points"] = points
                with self.assertRaises(ValueError):
                    verify(report, "C01", SHA, SHA)
        report = fixture("C01")
        report["planning_attempts"][0]["start"] = {"map_xy": [9., 9.]}
        with self.assertRaises(ValueError):
            verify(report, "C01", SHA, SHA)

    def test_resolution_contract(self):
        for bad in (None, 0., -1., False, float("inf"), .1):
            with self.subTest(resolution=bad):
                report = fixture("C01")
                report["legs"][0]["map_resolution_m"] = bad
                with self.assertRaises(ValueError):
                    verify(report, "C01", SHA, SHA)

    def test_geometry_digest_is_recomputed(self):
        for key, value in (("origin_xyz", [-2., -2., 0.]), ("shape", [100, 111]),
                           ("origin_quaternion", [0., 0., 1., 0.]), ("yaw_rad", 1.)):
            with self.subTest(field=key):
                report = fixture("C01")
                report["planning_attempts"][0]["geometry"][key] = value
                with self.assertRaisesRegex(ValueError, "geometry digest"):
                    verify(report, "C01", SHA, SHA)

        report = fixture("C01")
        for record in (report["legs"][0], report["planning_attempts"][0]):
            record["map_geometry_sha256"] = "c" * 64
        with self.assertRaisesRegex(ValueError, "geometry digest"):
            verify(report, "C01", SHA, SHA)

    def test_malformed_geometry_even_with_matching_digest(self):
        for key, value in (("frame", "odom"), ("shape", [True, 111]),
                           ("shape", [0, 111]), ("shape", [102., 111]),
                           ("origin_xyz", [0., 0.]), ("origin_xyz", [False, 0., 0.]),
                           ("origin_quaternion", [0., 0., 0.]),
                           ("yaw_rad", "0")):
            with self.subTest(field=key, value=value):
                report = fixture("C01")
                attempt = report["planning_attempts"][0]
                attempt["geometry"][key] = value
                attempt["map_geometry_sha256"] = digest(attempt["geometry"])
                report["legs"][0]["map_geometry_sha256"] = attempt["map_geometry_sha256"]
                with self.assertRaisesRegex(ValueError, "invalid map geometry"):
                    verify(report, "C01", SHA, SHA)

    def test_geometry_missing_nonfinite_or_extra_fields(self):
        for name, change in (
                ("missing shape", lambda g: g.pop("shape")),
                ("nonfinite origin", lambda g: g.update(origin_xyz=[float("nan"), 0., 0.])),
                ("nonfinite yaw", lambda g: g.update(yaw_rad=float("inf"))),
                ("extra field", lambda g: g.update(extra="unexpected"))):
            with self.subTest(case=name):
                report = fixture("C01")
                change(report["planning_attempts"][0]["geometry"])
                with self.assertRaisesRegex(ValueError, "invalid map geometry"):
                    verify(report, "C01", SHA, SHA)

    def test_geometry_numeric_representation(self):
        report = fixture("C01")
        # A JSON reader may represent integral coordinates as ints. Grid emits
        # ROS-derived numeric fields as floats.
        report["planning_attempts"][0]["geometry"].update(
            origin_xyz=[-1, -2, 0], origin_quaternion=[0, 0, 0, 1], yaw_rad=0)
        verify(report, "C01", SHA, SHA)

    def test_start_may_lie_at_grid_cell_corner(self):
        report = fixture("C01")
        report["legs"][0]["points"][0] = [.025, -.025]
        verify(report, "C01", SHA, SHA)

    def test_c04_return_leg_start_matches_outbound_final(self):
        report = fixture()
        report["legs"][1]["start_map_xy"] = [.6, .25]
        report["planning_attempts"][1]["start"]["map_xy"] = [.6, .25]
        report["legs"][1]["points"][0] = [.6, .25]
        with self.assertRaisesRegex(ValueError, r"map delta=0\.1 m; continuous motion unverified"):
            verify(report, "C04", SHA, SHA)

        report = fixture()
        report["legs"][1]["start_map_xy"] = [.6, .1500005]
        report["planning_attempts"][1]["start"]["map_xy"] = [.6, .1500005]
        report["legs"][1]["points"][0] = [.6, .1500005]
        verify(report, "C04", SHA, SHA)

    def test_c04_stationary_handoff_allows_bounded_settling_gap(self):
        report = fixture()
        report["legs"][1]["start_map_xy"] = [.625, .15]
        report["legs"][1]["points"][0] = [.625, .15]
        report["planning_attempts"][1]["start"]["map_xy"] = [.625, .15]
        report["interleg_transition"] = {
            "outbound_final_map_xy": [.6, .15],
            "return_start_map_xy": [.625, .15],
            "map_gap_m": .025,
            "stationary_gate_passed": True,
        }
        verify(report, "C04", SHA, SHA)

        report["interleg_transition"]["stationary_gate_passed"] = False
        with self.assertRaisesRegex(ValueError, "continuous motion unverified"):
            verify(report, "C04", SHA, SHA)

    def test_c04_stationary_handoff_rejects_gap_above_map_resolution(self):
        report = fixture()
        report["legs"][1]["start_map_xy"] = [.66, .15]
        report["legs"][1]["points"][0] = [.66, .15]
        report["planning_attempts"][1]["start"]["map_xy"] = [.66, .15]
        report["interleg_transition"] = {
            "outbound_final_map_xy": [.6, .15],
            "return_start_map_xy": [.66, .15],
            "map_gap_m": .06,
            "stationary_gate_passed": True,
        }
        with self.assertRaisesRegex(ValueError, "continuous motion unverified"):
            verify(report, "C04", SHA, SHA)

    def test_c04_shifted_home_anchor(self):
        report = fixture()
        for attempt in report['planning_attempts']:
            attempt['home']['map_xy'] = [3., 3.]
        report['planning_attempts'][1]['target']['map_xy'] = [3., 3.]
        report['legs'][1].update(goal_map_xy=[3., 3.], final_map_xy=[3., 3.],
                                 final_error_m=0., points=[[.6, .15], [3., 3.]])
        with self.assertRaisesRegex(ValueError, 'outbound home differs'):
            verify(report, 'C04', SHA, SHA)

    def test_c04_return_home_binding(self):
        # A formally 'successful' action unrelated to the outbound home
        # does not demonstrate a return leg.
        report = fixture()
        report["legs"][1].update(goal_map_xy=[3., 3.], final_map_xy=[3., 3.],
                                 final_error_m=0., points=[[.6, .15], [3., 3.]])
        with self.assertRaises(ValueError):
            verify(report, "C04", SHA, SHA)
        for key, value in (("target", None), ("target", {"map_xy": [3., 3.]}),
                           ("home", {"map_xy": [3., 3.]})):
            with self.subTest(key=key, value=value):
                report = fixture()
                report["planning_attempts"][1][key] = value
                with self.assertRaises(ValueError):
                    verify(report, "C04", SHA, SHA)
        report = fixture()
        report["legs"][1].update(goal_map_xy=[.025, -.025], final_map_xy=[.025, -.025],
                                 final_error_m=0., points=[[.6, .15], [.025, -.025]])
        verify(report, "C04", SHA, SHA)
