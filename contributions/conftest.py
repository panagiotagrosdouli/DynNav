"""Collection rules for contribution tests that need hardware-side runtimes.

The C02 files below are named ``test_*`` but are command-line ROS 2 integration
checks: they need rclpy and take file arguments, so their workflows run them directly.
The C03 module sits in a folder named ``code``, which clashes with the standard
library module of the same name; ``tests/test_c02_route_gate_contract.py`` runs it.
"""

collect_ignore = [
    "02_uncertainty_calibration/experiments/test_native_radius_atomic.py",
    "02_uncertainty_calibration/experiments/test_native_radius_timestamp.py",
    "02_uncertainty_calibration/experiments/test_native_radius_watchdog.py",
    "02_uncertainty_calibration/experiments/test_nav2_command_gate.py",
    "02_uncertainty_calibration/experiments/test_nav2_speed_consumer.py",
    "03_belief_risk_planning/code/test_c02_route_gate.py",
]
