"""Strict paired-observation C04/C05 diagnostics; no actuation."""
import math
from dataclasses import dataclass

try:
    from .returnability_gate import gate_risk
except ImportError:
    from returnability_gate import gate_risk


@dataclass(frozen=True)
class Decision:
    reason: str
    consumed_pair: bool
    output: object


class PairedSupervisor:
    """One controller update per new pair; repeated polling cannot recover.

    Call observe only for assembled pairs from one monotonic receipt clock.
    Both timestamps must strictly advance. Partial or regressed pairs stop;
    exact duplicates are read-only unless expired. A poll is mandatory during
    input silence. All results are policy diagnostics, not motor commands.
    """

    def __init__(self, controller, max_age):
        self.max_age = float(max_age)
        if not math.isfinite(self.max_age) or self.max_age <= 0:
            raise ValueError("max_age must be positive and finite")
        self.controller = controller
        self.last_now = None
        self.last_pair = None
        self.last_values = None
        self.output = controller.update(None)

    def _time(self, now):
        try:
            now = float(now)
            if not math.isfinite(now) or now < 0 or (
                    self.last_now is not None and now < self.last_now):
                return None
        except (TypeError, ValueError, OverflowError):
            return None
        self.last_now = now
        return now

    def _stop(self, reason):
        self.output = self.controller.update(None)
        return Decision(reason, False, self.output)

    def poll(self, now):
        now = self._time(now)
        if now is None:
            return self._stop("invalid_or_regressed_clock")
        if self.last_pair is None:
            return self._stop("missing_pair")
        if any(not 0 <= now - stamp < self.max_age for stamp in self.last_pair):
            return self._stop("pair_expired")
        return Decision("no_new_pair", False, self.output)

    def observe(self, risk, return_cost, unreachable_cost, *, now,
                risk_time, return_time):
        now = self._time(now)
        if now is None:
            return self._stop("invalid_or_regressed_clock")
        try:
            pair = (float(risk_time), float(return_time))
            if any(not math.isfinite(t) or t < 0 or
                   not 0 <= now - t < self.max_age for t in pair):
                raise ValueError
        except (TypeError, ValueError, OverflowError):
            return self._stop("invalid_or_stale_pair")
        try:
            values = tuple(float(v) for v in (risk, return_cost, unreachable_cost))
            if not all(map(math.isfinite, values)):
                raise ValueError
        except (TypeError, ValueError, OverflowError):
            values = None
        if self.last_pair is not None:
            if pair == self.last_pair:
                if values is None or values != self.last_values:
                    return self._stop("conflicting_duplicate")
                return Decision("duplicate_pair", False, self.output)
            if any(a <= b for a, b in zip(pair, self.last_pair, strict=False)):
                return self._stop("partial_or_regressed_pair")
        expired = self.last_pair is not None and any(
            now - stamp >= self.max_age for stamp in self.last_pair)
        if expired:
            self._stop("previous_pair_expired")
        # Even invalid payloads consume their timestamps; they cannot be
        # corrected in place to manufacture an additional recovery sample.
        self.last_pair, self.last_values = pair, values
        gate = gate_risk(risk, return_cost, unreachable_cost, now=now,
                         risk_time=pair[0], return_time=pair[1], max_age=self.max_age)
        self.output = self.controller.update(gate.policy_risk)
        reason = "previous_pair_expired/" + gate.reason if expired else gate.reason
        return Decision(reason, True, self.output)
