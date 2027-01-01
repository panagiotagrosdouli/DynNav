"""Collection rules for contribution tests that need hardware-side runtimes.

The C02 files below are named ``test_*`` but are command-line ROS 2 integration
checks: they need rclpy and take file arguments, so their workflows run them directly.
The C03 module sits in a folder named ``code``, which clashes with the standard
library module of the same name; ``tests/test_c02_route_gate_contract.py`` runs it.
"""

from importlib.util import find_spec

collect_ignore = [
    "02_uncertainty_calibration/experiments/test_native_radius_atomic.py",
    "02_uncertainty_calibration/experiments/test_native_radius_timestamp.py",
    "02_uncertainty_calibration/experiments/test_native_radius_watchdog.py",
    "02_uncertainty_calibration/experiments/test_nav2_command_gate.py",
    "02_uncertainty_calibration/experiments/test_nav2_speed_consumer.py",
    "03_belief_risk_planning/code/test_c02_route_gate.py",
]

# These need an optional package. Without it they are left out, and the run says so.
NEEDS = {
    "02_uncertainty_calibration/experiments/test_cross_session_calibration.py": "rosbags",
    "02_uncertainty_calibration/experiments/test_native_external.py": "torch",
    "03_belief_risk_planning/experiments/test_cross_session_route_risk.py": "rosbags",
    "04_irreversibility_returnability/experiments/test_temporal_returnability.py": "rosbags",
}
LEFT_OUT = [path for path, package in NEEDS.items() if find_spec(package) is None]
collect_ignore += LEFT_OUT


def pytest_report_header():
    """Name every file that was left out and the package it needs."""
    return [f"left out: {path} (needs {NEEDS[path]})" for path in LEFT_OUT]
