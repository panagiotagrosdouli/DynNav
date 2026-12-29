"""Assemble C02/C03 route selection and C04 return cost for C05 diagnostics."""
import math
from dataclasses import dataclass
from importlib import import_module

import numpy as np

from .pair_ingress import Pair

route = import_module("contributions.03_belief_risk_planning.code.c02_route_gate")
returns = import_module("contributions.04_irreversibility_returnability.code.returnability_map")


@dataclass(frozen=True)
class Config:
    context_id: str
    frame_id: str
    max_age_s: float = 2.0
    max_skew_s: float = 0.5
    horizon_s: float = 1.0
    footprint_m: float = 0.2
    radius_cap_m: float = 0.5
    lambda_value: float = 1.0
    alpha: float = 0.95
    return_tau: float = 0.85

    def __post_init__(self):
        values = (self.max_age_s, self.max_skew_s, self.horizon_s,
                  self.footprint_m, self.radius_cap_m, self.lambda_value,
                  self.alpha, self.return_tau)
        if (not self.context_id.strip() or not self.frame_id.strip()
                or not all(math.isfinite(v) for v in values)
                or min(self.max_age_s, self.horizon_s) <= 0
                or min(self.max_skew_s, self.footprint_m, self.radius_cap_m,
                       self.lambda_value) < 0
                or not 0 <= self.alpha < 1 or not 0 <= self.return_tau <= 1):
            raise ValueError("invalid mission producer configuration")


@dataclass(frozen=True)
class Snapshot:
    context_id: str
    frame_id: str
    risk_sequence: int
    return_sequence: int
    risk_time_s: float
    return_time_s: float
    uncertainty: object
    candidates: tuple
    width: int
    height: int
    free_mask: object
    irreversibility: object
    base: tuple
    current: tuple


@dataclass(frozen=True)
class Production:
    pair: Pair | None
    reason: str
    route_result: dict | None = None


class MissionPairProducer:
    """Consume assembled, single-clock snapshots; output research diagnostics.

    Source must guarantee identity, frame and timestamp semantics. Current-cell
    returnability is not a certificate for every cell of a selected path.
    """

    def __init__(self, cfg):
        self.cfg = cfg
        self.last_ids = None
        self.last_times = None
        self.last_now = None
        self.return_cfg = returns.ReturnabilityConfig(tau=cfg.return_tau)

    def process(self, snapshot, now_s):
        cfg = self.cfg
        if (snapshot.context_id, snapshot.frame_id) != (cfg.context_id, cfg.frame_id):
            return Production(None, "context_or_frame_mismatch")
        ids = snapshot.risk_sequence, snapshot.return_sequence
        if any(type(n) is not int or not 0 <= n < 2**64 for n in ids):
            return Production(None, "invalid_sequence")
        if self.last_ids is not None and any(a <= b for a, b in zip(ids, self.last_ids, strict=False)):
            return Production(None, "nonadvancing_sequence")
        self.last_ids = ids
        sentinel = self.return_cfg.unreachable_cost

        def build(reason, risk=None, cost=None, result=None):
            return Production(Pair(cfg.context_id, *ids, risk is not None,
                                   cost is not None, risk if risk is not None else 0.0,
                                   cost if cost is not None else sentinel, sentinel),
                              reason, result)

        try:
            times = (float(snapshot.risk_time_s), float(snapshot.return_time_s),
                     float(snapshot.uncertainty.timestamp_s))
            now = float(now_s)
            if (not math.isfinite(now) or now <= 0
                    or self.last_now is not None and now < self.last_now):
                return build("invalid_clock")
            self.last_now = now
            if (not all(math.isfinite(t) and t >= 0 and 0 <= now-t < cfg.max_age_s
                        for t in times) or max(times)-min(times) > cfg.max_skew_s):
                return build("stale_future_or_skewed_sources")
            if self.last_times is not None and any(a <= b for a, b in zip(times[:2], self.last_times, strict=False)):
                return build("nonadvancing_source_time")
        except (AttributeError, TypeError, ValueError, OverflowError):
            return build("invalid_source_time")
        self.last_times = times[:2]

        risk, cost, result = None, None, None
        try:
            names = [c.name for c in snapshot.candidates]
            if len(names) != len(set(names)) or any(not n.strip() for n in names):
                raise ValueError("candidate names must be distinct and nonempty")
            result = route.choose(snapshot.uncertainty, snapshot.candidates,
                                  now_s=now, horizon_s=cfg.horizon_s,
                                  max_age_s=cfg.max_age_s, footprint_m=cfg.footprint_m,
                                  radius_cap_m=cfg.radius_cap_m,
                                  lambda_value=cfg.lambda_value, alpha=cfg.alpha)
            if result["action"] == "CANDIDATE":
                value = float(result["metrics"]["max_risk"])
                if math.isfinite(value) and 0 <= value <= 1:
                    risk = value
        except (AttributeError, KeyError, TypeError, ValueError, OverflowError):
            result = {"action": "HOLD", "reason": "invalid_route_inputs"}
        try:
            w, h = snapshot.width, snapshot.height
            if (type(w) is not int or type(h) is not int or min(w, h) <= 0
                    or w*h > 250_000):
                raise ValueError("invalid or oversized grid")
            free = np.asarray(snapshot.free_mask)
            scores = np.asarray(snapshot.irreversibility, dtype=float)
            if free.dtype.kind != "b" or free.shape != (w*h,) or scores.shape != (w*h,):
                raise ValueError("invalid flat grid")
            if not returns.coord(snapshot.current, (h, w)):
                raise ValueError("invalid current cell")
            grid = returns.compute_return_cost_grid(free.reshape(h, w), scores.reshape(h, w),
                                                    snapshot.base, self.return_cfg)
            value = float(grid[snapshot.current])
            if math.isfinite(value) and 0 <= value <= sentinel:
                cost = value
        except (AttributeError, IndexError, TypeError, ValueError, OverflowError):
            pass
        reason = "evaluated" if risk is not None and cost is not None else "invalid_or_unavailable_output"
        return build(reason, risk, cost, result)
