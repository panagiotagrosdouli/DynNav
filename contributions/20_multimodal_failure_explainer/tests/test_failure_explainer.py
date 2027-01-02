"""Tests for C20: Multimodal Failure Explainer."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
import pytest

from multimodal_failure_explainer import (
    FailureEvent,
    FailureReport,
    FailureType,
    MultimodalFailureExplainer,
)


@pytest.fixture
def explainer():
    return MultimodalFailureExplainer()


@pytest.fixture
def collision_event():
    return FailureEvent(
        failure_type=FailureType.COLLISION,
        timestamp=12.5,
        robot_pos=(2.1, 0.8),
        robot_vel=(0.5, 0.0),
    )


@pytest.fixture
def timeout_event():
    return FailureEvent(
        failure_type=FailureType.TIMEOUT,
        timestamp=60.0,
        robot_pos=(1.0, 1.0),
        robot_vel=(0.0, 0.0),
    )


def test_failure_types_enum():
    assert FailureType.COLLISION.value == "collision"
    assert FailureType.TIMEOUT.value == "timeout"
    assert FailureType.IRREVERSIBLE.value == "irreversible_state"
    assert FailureType.GOAL_MISSED.value == "goal_missed"
    assert FailureType.SENSOR_FAULT.value == "sensor_fault"
    assert FailureType.SAFETY_VIOLATION.value == "safety_violation"


def test_failure_event_creation(collision_event):
    assert collision_event.failure_type == FailureType.COLLISION
    assert collision_event.timestamp == pytest.approx(12.5)
    assert collision_event.robot_pos == (2.1, 0.8)
    assert collision_event.frame is None
    assert collision_event.state_trajectory is None


def test_explainer_produces_report(explainer, collision_event):
    report = explainer.explain(collision_event)
    assert isinstance(report, FailureReport)


def test_report_has_correct_failure_type(explainer, collision_event):
    report = explainer.explain(collision_event)
    assert report.failure_type == FailureType.COLLISION.value


def test_report_has_corrective_actions(explainer, collision_event):
    report = explainer.explain(collision_event)
    assert isinstance(report.corrective_actions, list)
    assert len(report.corrective_actions) > 0


def test_report_confidence_range(explainer, collision_event):
    report = explainer.explain(collision_event)
    assert 0.0 <= report.confidence <= 1.0


def test_timeout_event_report(explainer, timeout_event):
    report = explainer.explain(timeout_event)
    assert report.failure_type == FailureType.TIMEOUT.value
    assert len(report.corrective_actions) > 0


def test_report_with_stl_robustness(explainer):
    event = FailureEvent(
        failure_type=FailureType.SAFETY_VIOLATION,
        timestamp=5.0,
        robot_pos=(0.5, 0.5),
        robot_vel=(0.3, 0.1),
        stl_robustness={"min_obstacle_distance": -0.05, "speed_bound": 0.1},
    )
    report = explainer.explain(event)
    assert isinstance(report.stl_summary, str)
    assert len(report.stl_summary) > 0


def test_report_with_frame(explainer):
    frame = np.zeros((64, 64, 3), dtype=np.uint8)
    frame[20:40, 20:40] = [255, 0, 0]
    event = FailureEvent(
        failure_type=FailureType.COLLISION,
        timestamp=3.0,
        robot_pos=(1.0, 0.0),
        robot_vel=(0.4, 0.0),
        frame=frame,
    )
    report = explainer.explain(event)
    assert isinstance(report.scene_description, str)


def test_root_causes_list(explainer, collision_event):
    report = explainer.explain(collision_event)
    assert isinstance(report.root_causes, list)
    for cause, weight in report.root_causes:
        assert isinstance(cause, str)
        assert isinstance(weight, (int, float))


def test_irreversible_state_report(explainer):
    event = FailureEvent(
        failure_type=FailureType.IRREVERSIBLE,
        timestamp=25.0,
        robot_pos=(3.0, 3.0),
        robot_vel=(0.0, 0.0),
    )
    report = explainer.explain(event)
    assert report.failure_type == FailureType.IRREVERSIBLE.value
    assert len(report.corrective_actions) > 0


def test_multiple_failures_independent(explainer):
    events = [
        FailureEvent(ft, t, (x, 0.0), (0.1, 0.0))
        for t, (ft, x) in enumerate([
            (FailureType.COLLISION, 1.0),
            (FailureType.TIMEOUT, 2.0),
            (FailureType.GOAL_MISSED, 3.0),
        ])
    ]
    reports = [explainer.explain(e) for e in events]
    failure_types = [r.failure_type for r in reports]
    assert len(set(failure_types)) == 3


def test_causes_follow_the_event_and_are_withheld_without_measurements(explainer):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "14_causal_risk_attribution"))
    from causal_risk import NavigationSCM

    def report(noise):
        values = NavigationSCM().observational_query(noise)
        return explainer.explain(FailureEvent(FailureType.COLLISION, 0.0, (0.0, 0.0), (0.1, 0.0), causal_observation=values))

    assert report({"map_accuracy": 5.0}).root_causes[0][0] == "map_accuracy"
    assert report({"localization_error": -5.0}).root_causes[0][0] == "localization_error"
    unmeasured = explainer.explain(FailureEvent(FailureType.COLLISION, 0.0, (0.0, 0.0), (0.1, 0.0)))
    assert unmeasured.root_causes == []
    assert unmeasured.to_dict()["causal_attribution_status"] == "no_measured_evidence"
    assert report({"map_accuracy": 5.0}).to_dict()["causal_attribution_status"] == "ranked_from_measurements"
    assert report({"map_accuracy": 5.0}).confidence == 0.0  # there is no calibrated confidence
