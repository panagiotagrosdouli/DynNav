"""History runner ROS launch CLI contract; requires the native ROS environment."""
from importlib import import_module
from pathlib import Path

import pytest

pytest.importorskip("rclpy")
_parse_args = import_module("dynnav_nav2_benchmark.history_dynamic_runner")._parse_args


def test_history_runner_accepts_ros_launch_arguments():
    args = _parse_args([
        "history_dynamic_execution_benchmark", "--scenario", "scenario.yaml",
        "--blocker-sdf", "blocker.sdf", "--output", "results",
        "--repetitions", "3", "--ros-args", "-r",
        "__node:=dynnav_history_execution_benchmark",
    ])
    assert args.scenario == Path("scenario.yaml")
    assert args.blocker_sdf == Path("blocker.sdf")
    assert args.output == Path("results")
    assert args.repetitions == 3


def test_history_runner_rejects_unknown_application_argument():
    with pytest.raises(SystemExit):
        _parse_args([
            "history_dynamic_execution_benchmark", "--scenario", "scenario.yaml",
            "--blocker-sdf", "blocker.sdf", "--output", "results", "--typo",
        ])
