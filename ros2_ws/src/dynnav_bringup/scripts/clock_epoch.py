"""Bounded waits that invalidate a commissioning attempt on a clock reset."""


class ClockResetError(RuntimeError):
    """The observed simulation clock moved backward during an attempt."""


def require_epoch(expected, observed):
    """Reject observations from a different simulation-clock generation."""
    if expected is not None and observed != expected:
        raise ClockResetError(
            f"simulation clock reset during commissioning (epoch {expected} -> {observed})"
        )


def wait_until(predicate, seconds, *, spin, running, monotonic, epoch, expected=None):
    """Wait using wall time; check epoch before and after each callback dispatch.

    Omitting expected is intentional for startup and cancellation cleanup, where
    the old goal still needs to be cancelled even after a reset.
    """
    deadline = monotonic() + seconds
    require_epoch(expected, epoch())
    while running() and monotonic() < deadline:
        spin()
        require_epoch(expected, epoch())
        if predicate():
            require_epoch(expected, epoch())
            return True
    require_epoch(expected, epoch())
    return False
