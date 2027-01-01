"""Multi-sensor trust fusion for the DynNav security research prototype."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from enum import Enum
from math import exp, fsum, isfinite, log, prod

from .events import TrustState


class FusionMethod(str, Enum):
    MINIMUM = "minimum"
    WEIGHTED_MEAN = "weighted_mean"
    RELIABILITY_WEIGHTED = "reliability_weighted"
    BAYESIAN_STYLE = "bayesian_style"
    MAJORITY_CONSISTENCY = "majority_consistency"


@dataclass(frozen=True)
class FusedTrust:
    value: float
    confidence: float
    method: FusionMethod
    contributors: tuple[str, ...]
    diagnostics: dict[str, float]


def _clip(value: float) -> float:
    return max(0.0, min(1.0, float(value)))


def fuse_trust(
    states: Mapping[str, TrustState],
    method: FusionMethod | str = FusionMethod.RELIABILITY_WEIGHTED,
    weights: Mapping[str, float] | None = None,
) -> FusedTrust:
    """Combine the trust of several sources."""
    if not states:
        raise ValueError("at least one trust state is required")
    method = FusionMethod(method)
    names = tuple(sorted(states))
    for name in names:
        if (
            states[name].source_id != name
            or not 0 <= states[name].filtered_trust <= 1
            or not 0 <= states[name].confidence <= 1
        ):
            raise ValueError("invalid source trust state")
    trust = {name: _clip(states[name].filtered_trust) for name in names}
    confidence = {name: _clip(states[name].confidence) for name in names}
    configured = weights or {}
    if any(name not in states or not isfinite(w) or w < 0 for name, w in configured.items()):
        raise ValueError("invalid fusion weights")
    scale = max(configured.get(name, 1.0) for name in names)
    if method in {FusionMethod.WEIGHTED_MEAN, FusionMethod.RELIABILITY_WEIGHTED} and scale <= 0:
        raise ValueError("fusion weights must contain a positive value")

    if method is FusionMethod.MINIMUM:
        value = min(trust.values())
        fused_confidence = confidence[min(trust, key=trust.get)]
    elif method is FusionMethod.WEIGHTED_MEAN:
        effective = {name: (float(configured.get(name, 1.0)) / scale) for name in names}
        denominator = sum(effective.values())
        if denominator <= 0.0:
            raise ValueError("fusion weights must contain a positive value")
        value = sum(effective[name] * trust[name] for name in names) / denominator
        fused_confidence = sum(effective[name] * confidence[name] for name in names) / denominator
    elif method is FusionMethod.RELIABILITY_WEIGHTED:
        effective = {
            name: (float(configured.get(name, 1.0)) / scale) * max(confidence[name], 1e-6)
            for name in names
        }
        denominator = sum(effective.values())
        value = sum(effective[name] * trust[name] for name in names) / denominator
        fused_confidence = sum(effective[name] * confidence[name] for name in names) / denominator
    elif method is FusionMethod.BAYESIAN_STYLE:
        log_odds = fsum(
            log(max(1e-9, trust[name] * confidence[name]))
            - log(max(1e-9, (1.0 - trust[name]) * confidence[name]))
            for name in names
        )
        value = 1.0 / (1.0 + exp(-log_odds)) if log_odds >= 0 else exp(log_odds) / (1.0 + exp(log_odds))
        fused_confidence = 1.0 - prod(1.0 - confidence[name] for name in names)
    else:
        healthy_votes = sum(value >= 0.5 for value in trust.values())
        value = healthy_votes / len(names)
        fused_confidence = sum(confidence.values()) / len(names)

    return FusedTrust(
        value=_clip(value),
        confidence=_clip(fused_confidence),
        method=method,
        contributors=names,
        diagnostics={"minimum": min(trust.values()), "maximum": max(trust.values())},
    )
