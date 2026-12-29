"""Finite candidate selection with fractional spatial CVaR and risk intervals."""
from dataclasses import dataclass
from math import floor, fsum, isfinite


def fractional_cvar(scores, alpha=0.95):
    """Uniform spatial upper-tail average, not stochastic collision CVaR."""
    values = tuple(scores)
    if not values or not isfinite(alpha) or not 0 <= alpha < 1:
        raise ValueError("invalid tail or empty scores")
    if any(not isfinite(x) or not 0 <= x <= 1 for x in values):
        raise ValueError("invalid normalized score")
    ordered = sorted(values, reverse=True)
    mass = (1 - alpha) * len(ordered)
    k = floor(mass)
    remainder = mass - k
    return fsum((fsum(ordered[:k]), remainder * ordered[k] if k < len(ordered) else 0.0)) / mass


@dataclass(frozen=True)
class IntervalCandidate:
    name: str
    length_m: float
    min_clearance_m: float
    lower_scores: tuple[float, ...]
    upper_scores: tuple[float, ...]


def objective_interval(candidate, lambda_value, alpha):
    """Monotonic CVaR gives exact extrema on the per-route score box."""
    c = candidate
    if not isinstance(c.name, str) or not c.name.strip():
        raise ValueError("invalid name")
    if not all(isfinite(x) and x >= 0 for x in (c.length_m, c.min_clearance_m, lambda_value)):
        raise ValueError("invalid length, clearance or weight")
    if len(c.lower_scores) != len(c.upper_scores) or any(l > u for l, u in zip(c.lower_scores, c.upper_scores, strict=False)):
        raise ValueError("invalid score intervals")
    lower = c.length_m + lambda_value * fractional_cvar(c.lower_scores, alpha)
    upper = c.length_m + lambda_value * fractional_cvar(c.upper_scores, alpha)
    if not isfinite(lower) or not isfinite(upper):
        raise ValueError("objective overflow")
    return lower, upper


def minimax_regret(intervals):
    """Exact worst-case regret for independent candidate objective intervals.

    Shared-cell constraints can only reduce the bound. Exclude self-comparison.
    """
    if not intervals or any(not isfinite(l) or not isfinite(u) or l > u for l, u in intervals.values()):
        raise ValueError("invalid objective intervals")
    return {name: max((0.0, *(upper - lo for other, (lo, _) in intervals.items() if other != name)))
            for name, (_, upper) in intervals.items()}


def choose_interval(packet, candidates, *, now_s, horizon_s, max_age_s, footprint_m,
                    radius_cap_m, lambda_value, alpha=0.95, regret_cap=None):
    """C02-compatible experimental gate; HOLD is not an actuator command.

    Caller must supply synchronized, same-frame clearance and justified score
    bounds. Neither the radius nor the intervals are certified here.
    """
    config = (now_s, horizon_s, max_age_s, footprint_m, radius_cap_m, lambda_value, alpha)
    if (not all(isfinite(x) for x in config) or horizon_s <= 0
            or min(max_age_s, footprint_m, radius_cap_m, lambda_value) < 0 or not 0 <= alpha < 1
            or (regret_cap is not None and (not isfinite(regret_cap) or regret_cap < 0))):
        raise ValueError("invalid configuration")
    def hold(reason):
        return {"action": "HOLD", "reason": reason}
    if not packet.issued or not packet.quality_ok or packet.radius_m is None:
        return hold("uncertainty_unavailable")
    radius = packet.radius_m
    age = now_s - packet.timestamp_s
    if (not all(isfinite(x) for x in (radius, age, packet.horizon_s))
            or not 0 <= radius <= radius_cap_m or not 0 <= age <= max_age_s
            or packet.horizon_s != horizon_s):
        return hold("invalid_or_stale_uncertainty")
    eligible = {}
    seen = set()
    try:
        for c in candidates:
            interval = objective_interval(c, lambda_value, alpha)
            if c.name in seen:
                raise ValueError("duplicate candidate")
            seen.add(c.name)
            if c.min_clearance_m >= footprint_m + radius:
                eligible[c.name] = interval
    except (ValueError, TypeError, OverflowError):
        return hold("invalid_candidate")
    if not eligible:
        return hold("no_eligible_candidate")
    regrets = minimax_regret(eligible)
    winner = min(eligible, key=lambda n: (regrets[n], eligible[n][1], eligible[n][0], n))
    if regret_cap is not None and regrets[winner] > regret_cap:
        return {**hold("regret_cap_exceeded"), "best_regret_bound": regrets[winner]}
    return {"action": "CANDIDATE", "name": winner, "objective_intervals": eligible,
            "regret_bounds": regrets, "worst_case_regret": regrets[winner]}
