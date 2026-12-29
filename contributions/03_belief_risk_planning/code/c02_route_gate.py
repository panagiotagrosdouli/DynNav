"""Experimental C02 -> C03 candidate gate; not a collision safety certificate."""
from dataclasses import dataclass
from math import isfinite

try:
    from .risk_tradeoff_analyzer import evaluate_plan
except ImportError:
    from risk_tradeoff_analyzer import evaluate_plan

@dataclass(frozen=True)
class Packet:
    issued: bool
    radius_m: float | None
    timestamp_s: float
    horizon_s: float
    quality_ok: bool

@dataclass(frozen=True)
class Candidate:
    name: str
    length_m: float
    min_clearance_m: float
    risk_samples: tuple[float, ...]


def choose(packet, candidates, *, now_s, horizon_s, max_age_s, footprint_m,
           radius_cap_m, lambda_value, alpha=.95):
    """Return HOLD or a ranked candidate; never substitute zero for missing radius.

    Clearance must be supplied in the same map/frame, for the entire candidate.
    Risk samples remain independently supplied normalized scores, not probabilities.
    A selected candidate is not an actuator command or validated physical fallback.
    """
    config = (now_s, horizon_s, max_age_s, footprint_m, radius_cap_m, lambda_value, alpha)
    if not all(isfinite(x) for x in config) or horizon_s <= 0 or min(max_age_s, footprint_m, radius_cap_m, lambda_value) < 0 or not 0 <= alpha < 1:
        raise ValueError('invalid configuration')
    if not packet.issued or not packet.quality_ok or packet.radius_m is None:
        return {'action': 'HOLD', 'reason': 'uncertainty_unavailable'}
    r = packet.radius_m
    age = now_s - packet.timestamp_s
    if not all(isfinite(x) for x in (r, age, packet.horizon_s)) or not 0 <= r <= radius_cap_m or not 0 <= age <= max_age_s or packet.horizon_s != horizon_s:
        return {'action': 'HOLD', 'reason': 'invalid_or_stale_uncertainty'}
    eligible = []
    for c in candidates:
        if not all(isfinite(x) and x >= 0 for x in (c.length_m, c.min_clearance_m)) or not c.risk_samples or not all(isfinite(x) and 0 <= x <= 1 for x in c.risk_samples):
            return {'action': 'HOLD', 'reason': 'invalid_candidate'}
        if c.min_clearance_m >= footprint_m + r:
            metrics = evaluate_plan(c.name, lambda_value, c.length_m, c.risk_samples, alpha)
            eligible.append(metrics)
    if not eligible:
        return {'action': 'HOLD', 'reason': 'no_eligible_candidate'}
    best = min(eligible, key=lambda x: (x.total_objective, x.path_length, x.method))
    return {'action': 'CANDIDATE', 'reason': 'passes_experimental_gate', 'metrics': best.to_dict()}
