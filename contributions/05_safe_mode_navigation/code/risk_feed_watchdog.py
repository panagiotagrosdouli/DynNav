"""Deterministic arrival-time watchdog for C05 diagnostics (not actuation)."""
from __future__ import annotations

import math
from dataclasses import dataclass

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

    def poll(self, now: float) -> Diagnostic | None:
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
        self.last_received = now
        self.stale_latched = False
        output = Diagnostic(self.controller.update(risk), "observation")
        return (output,) if expired is None else (expired, output)
