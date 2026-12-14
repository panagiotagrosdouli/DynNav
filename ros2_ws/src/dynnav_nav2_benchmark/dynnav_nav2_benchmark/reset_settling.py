"""ROS-independent pre-navigation settling gate; never reconstruct motion."""
from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass
class ResetSettlingGate:
    target_x: float
    target_y: float
    tolerance_m: float
    earliest_stamp_ns: int
    stable_duration_ns: int = 1_000_000_000
    max_motion_m: float = .02
    max_age_ns: int = 250_000_000
    anchor: tuple[float, float] | None = None
    stable_since_ns: int | None = None
    last_stamp_ns: int | None = None
    accepted: int = 0

    def observe(self, x, y, stamp_ns, now_ns):
        if not math.isfinite(x) or not math.isfinite(y):
            raise ValueError("nonfinite reset pose")
        if stamp_ns <= self.earliest_stamp_ns or not 0 <= now_ns-stamp_ns <= self.max_age_ns:
            return False
        if self.last_stamp_ns is not None and stamp_ns <= self.last_stamp_ns:
            return False
        self.last_stamp_ns = stamp_ns
        if math.hypot(x-self.target_x, y-self.target_y) > self.tolerance_m:
            self.anchor = None
            self.stable_since_ns = None
            self.accepted = 0
            return False
        if self.anchor is None or math.hypot(x-self.anchor[0], y-self.anchor[1]) > self.max_motion_m:
            self.anchor = (x, y)
            self.stable_since_ns = stamp_ns
            self.accepted = 1
            return False
        self.accepted += 1
        return self.accepted >= 3 and stamp_ns-self.stable_since_ns >= self.stable_duration_ns
