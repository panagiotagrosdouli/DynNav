"""Sequence-aware ingress for a single ROS pair stream; diagnostics only."""
import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Pair:
    context_id: str
    risk_sequence: int
    return_sequence: int
    risk_valid: bool
    return_valid: bool
    risk_proxy: float
    return_cost: float
    unreachable_cost: float


@dataclass(frozen=True)
class Receipt:
    reason: str
    decision: object


def finite(value):
    try:
        value = float(value)
        return value if math.isfinite(value) else None
    except (TypeError, ValueError, OverflowError):
        return None


class PairIngress:
    """Use a single expected context and two strictly increasing sequence IDs.

    Receipt times come from this process, not the sender. Duplicate packets
    never refresh the receipt clock. A sender restart requires a new session.
    No source synchronization, physical safety or actuation claim is made.
    """

    def __init__(self, supervisor, context_id):
        if not isinstance(context_id, str) or not context_id.strip():
            raise ValueError("nonempty context_id required")
        self.supervisor = supervisor
        self.context_id = context_id
        self.last_ids = None
        self.last_payload = None
        self.last_receipt = None
        self.last_now = None

    def _time(self, now):
        now = finite(now)
        if now is None or now < 0 or (self.last_now is not None and now < self.last_now):
            return None
        self.last_now = now
        return now

    def _invalid(self, reason, now):
        # Public supervisor API: invalid pair timestamps fail closed and do
        # not change the last consumed timestamps.
        decision = self.supervisor.observe(None, None, None, now=now,
                                           risk_time=None, return_time=None)
        return Receipt(reason, decision)

    def poll(self, now):
        now = self._time(now)
        if now is None:
            return self._invalid("invalid_clock", now)
        return Receipt("watchdog", self.supervisor.poll(now))

    def receive(self, pair, now):
        now = self._time(now)
        if now is None:
            return self._invalid("invalid_clock", now)
        if pair.context_id != self.context_id:
            return self._invalid("context_mismatch", now)
        ids = (pair.risk_sequence, pair.return_sequence)
        if any(type(n) is not int or not 0 <= n < 2**64 for n in ids):
            return self._invalid("invalid_sequence", now)
        payload = (pair.risk_valid, pair.return_valid, finite(pair.risk_proxy),
                   finite(pair.return_cost), finite(pair.unreachable_cost))
        if self.last_ids is not None:
            if ids == self.last_ids:
                if payload != self.last_payload:
                    return self._invalid("conflicting_duplicate", now)
                return Receipt("duplicate", self.supervisor.poll(now))
            if any(a <= b for a, b in zip(ids, self.last_ids, strict=False)):
                return self._invalid("partial_or_regressed_sequence", now)
        if self.last_receipt is not None and now <= self.last_receipt:
            return self._invalid("nonadvancing_receipt_clock", now)
        self.last_ids, self.last_payload, self.last_receipt = ids, payload, now
        risk = payload[2] if pair.risk_valid is True else None
        cost = payload[3] if pair.return_valid is True else None
        decision = self.supervisor.observe(risk, cost, payload[4], now=now,
                                           risk_time=now, return_time=now)
        return Receipt("new_pair", decision)
