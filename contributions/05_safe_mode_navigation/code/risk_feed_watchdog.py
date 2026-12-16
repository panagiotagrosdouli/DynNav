"""Deterministic arrival-time watchdog for C05 diagnostics (not actuation)."""
from __future__ import annotations

import math
from dataclasses import dataclass

try:
    from .safe_mode_controller import SafeModeController, SafeModeOutput
except ImportError:
    from safe_mode_controller import SafeModeController, SafeModeOutput


@dataclass(frozen=True)
class Diagnostic:
    output: SafeModeOutput
    input_status: str


class RiskFeedWatchdog:
    """Stop before first observation and on each newly expired feed.

    Times are supplied by one monotonic clock. Float64 messages have no
    source timestamp, so freshness here means local arrival, not sensor age.
    """

    def __init__(self, timeout_seconds: float, controller: SafeModeController | None = None):
        if not math.isfinite(timeout_seconds) or timeout_seconds <= 0:
            raise ValueError("timeout must be finite and positive")
        self.timeout_seconds = timeout_seconds
        self.controller = controller if controller is not None else SafeModeController()
        self.last_received: float | None = None
        self.stale_latched = False
        self.last_clock: float | None = None

    def _clock_fault(self, now: float) -> Diagnostic | None:
        if not math.isfinite(now) or (self.last_clock is not None and now < self.last_clock):
            self.stale_latched = True
            return Diagnostic(self.controller.update(float("nan")), "invalid_clock")
        self.last_clock = now
        return None

    def poll(self, now: float) -> Diagnostic | None:
        fault = self._clock_fault(now)
        if fault is not None:
            return fault
        if self.stale_latched:
            return None
        if self.last_received is None:
            reason = "missing_at_startup"
        elif now - self.last_received >= self.timeout_seconds:
            reason = "arrival_timeout"
        else:
            return None
        self.stale_latched = True
        return Diagnostic(self.controller.update(float("nan")), reason)

    def receive(self, risk: float, now: float) -> tuple[Diagnostic, ...]:
        # A late callback must not bypass the watchdog if the timer has
        # not run yet. Reset recovery before consuming this observation.
        expired = self.poll(now)
        if expired is not None and expired.input_status == "invalid_clock":
            return (expired,)
        self.last_received = now
        self.stale_latched = False
        output = Diagnostic(self.controller.update(risk), "observation")
        return (output,) if expired is None else (expired, output)
