from types import SimpleNamespace

import numpy as np
import pytest

from dynnav.core import GridMap, Pose, Trajectory
from dynnav.ros2 import Ros2Adapter


def test_ros2_adapter_rejects_fractional_dimensions():
    message = SimpleNamespace(
        info=SimpleNamespace(width=1.5, height=1, resolution=1.0),
        data=[0],
    )
    with pytest.raises(ValueError):
        Ros2Adapter().occupancy_from_message(message)


def test_ros2_adapter_rejects_invalid_resolution():
    message = SimpleNamespace(
        info=SimpleNamespace(width=1, height=1, resolution=np.nan),
        data=[0],
    )
    with pytest.raises(ValueError):
        Ros2Adapter().occupancy_from_message(message)


def test_ros2_command_normalizes_mode_and_rejects_blank_mode():
    trajectory = Trajectory((Pose(0, 0), Pose(1, 0)), 1.0, 0.0, 1.0)
    adapter = Ros2Adapter()
    assert adapter.command_from_trajectory(trajectory, "  NOMINAL ").mode == "nominal"
    assert adapter.command_from_trajectory(trajectory, " ").reason == "invalid_mode"
