"""Read the completed ROS action result, not BasicNavigator's cached status."""
from __future__ import annotations


def navigation_result_details(future) -> tuple[bool, int, str]:
    # ROS action_msgs/GoalStatus terminal codes: SUCCEEDED=4, CANCELED=5, ABORTED=6.
    # BasicNavigator.status can still describe a preceding ComputePathToPose
    # when an executor directly spins the NavigateToPose result future.
    if future is None or not future.done():
        raise RuntimeError("navigation result future not complete")
    wrapped = future.result()
    if wrapped is None or wrapped.status not in (4, 5, 6):
        raise RuntimeError("navigation result missing terminal action status")
    raw = wrapped.result
    if raw is None:
        raise RuntimeError("navigation result payload missing")
    code = int(getattr(raw, "error_code", 0))
    return wrapped.status == 4 and code == 0, code, str(getattr(raw, "error_msg", ""))
