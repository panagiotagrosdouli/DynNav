from concurrent.futures import Future
from types import SimpleNamespace

import pytest

from dynnav_nav2_benchmark.navigation_result import navigation_result_details


@pytest.mark.parametrize(("status", "code", "success"), [(4, 0, True), (4, 100, False), (5, 0, False), (6, 0, False)])
def test_terminal_status_is_authoritative(status, code, success):
    future = Future()
    future.set_result(SimpleNamespace(status=status, result=SimpleNamespace(error_code=code, error_msg="detail")))
    assert navigation_result_details(future) == (success, code, "detail")


def test_missing_or_unfinished_result_fails_closed():
    with pytest.raises(RuntimeError, match="not complete"):
        navigation_result_details(Future())
    with pytest.raises(RuntimeError, match="not complete"):
        navigation_result_details(None)
    future = Future()
    future.set_result(SimpleNamespace(status=2, result=SimpleNamespace(error_code=0)))
    with pytest.raises(RuntimeError, match="terminal"):
        navigation_result_details(future)
