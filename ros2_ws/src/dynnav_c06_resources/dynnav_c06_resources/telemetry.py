"""C06 battery discharge integration; no inferred energy during missing data."""
import math


class DischargeIntegrator:
    def __init__(self, max_gap_s=2.0):
        if not math.isfinite(max_gap_s) or max_gap_s <= 0:
            raise ValueError("positive finite max_gap_s required")
        self.max_gap_s = max_gap_s
        self.previous = None
        self.high_water = None
        self.joules = 0.0
        self.covered_s = 0.0
        self.valid_intervals = 0
        self.rejected_samples = 0
        self.gaps = 0

    def update(self, stamp_s, voltage, current, present=True):
        try:
            t, v, i = map(float, (stamp_s, voltage, current))
            if not all(map(math.isfinite, (t, v, i))) or t <= 0 or v <= 0 or not present:
                raise ValueError
            power = max(0.0, -v*i)
            if not math.isfinite(power):
                raise ValueError
        except (ValueError, TypeError, OverflowError):
            self.previous = None
            self.rejected_samples += 1
            return None
        if self.high_water is not None and t <= self.high_water:
            self.previous = None
            self.rejected_samples += 1
            return None
        if self.previous is not None:
            old_t, old_power = self.previous
            dt = t-old_t
            energy = (old_power/2+power/2)*dt
            if dt <= self.max_gap_s and math.isfinite(self.joules+energy):
                self.joules += energy
                self.covered_s += dt
                self.valid_intervals += 1
            else:
                self.gaps += 1
        self.previous = (t, power)
        self.high_water = t
        return power

    def summary(self):
        return dict(observed_discharge_wh=self.joules/3600,
                    covered_s=self.covered_s, valid_intervals=self.valid_intervals,
                    rejected_samples=self.rejected_samples, gaps=self.gaps)


def valid_rssi(value):
    try:
        x = float(value)
        return x if math.isfinite(x) and -150 <= x <= 0 else None
    except (TypeError, ValueError, OverflowError):
        return None
