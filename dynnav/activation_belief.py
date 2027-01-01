"""Beliefs over latent arming of action-triggered topology hazards.

The V4 research model separates four events:
1. a trigger transition is known to have been executed;
2. that action may arm a latent environmental hazard;
3. the robot receives a noisy observation of the armed state; and
4. an armed hazard may later realize a topology closure.

This module keeps exact categorical beliefs for small hazard sets. It is a
reference implementation for falsification and validation, not a scalable
general POMDP solver.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from fractions import Fraction
from math import fsum, isclose, isfinite, prod
from sys import float_info
from types import MappingProxyType

from dynnav.commitment_hazard import CommitmentHazardModel
from dynnav.planners.grid_map import GridCell, GridMap
from dynnav.recoverability_belief import TopologyHazardBelief, exact_safe_return_probability


def _unit_interval(name: str, value: float) -> float:
    value = float(value)
    if not isfinite(value) or not 0.0 <= value <= 1.0:
        raise ValueError(f"{name} must be in [0, 1]")
    return value


def _posterior_from_products(
    terms: Iterable[tuple[frozenset[int], tuple[float, ...]]],
) -> dict[frozenset[int], float]:
    """Normalize nonnegative likelihood products without premature underflow.

    Use binary64 for normal products and exact rational products of the
    represented factors if any positive product is zero or subnormal. The
    returned posterior is still binary64; a sufficiently tiny posterior mass
    can round to zero. Callers validate probability inputs before invoking this.
    """
    positive = []
    grouped: dict[frozenset[int], list[float]] = {}
    needs_exact = False
    for active, factors in terms:
        if any(factor == 0.0 for factor in factors):
            continue
        positive.append((active, factors))
        joint = prod(factors)
        needs_exact |= joint < float_info.min
        grouped.setdefault(active, []).append(joint)

    if not positive:
        raise ValueError("observation has zero probability under the supplied model")
    if needs_exact:
        exact: dict[frozenset[int], Fraction] = {}
        for active, factors in positive:
            joint_exact = prod((Fraction(factor) for factor in factors), start=Fraction(1))
            exact[active] = exact.get(active, Fraction(0)) + joint_exact
        total_exact = sum(exact.values(), Fraction(0))
        return {active: float(mass / total_exact) for active, mass in exact.items()}

    masses = {active: fsum(joints) for active, joints in grouped.items()}
    evidence = fsum(masses.values())
    return {active: mass / evidence for active, mass in masses.items()}


@dataclass(frozen=True)
class ActivationBelief:
    """Categorical belief over the set of armed hazard indices."""

    probability_by_active_set: Mapping[frozenset[int], float]

    def __post_init__(self) -> None:
        normalized = {
            frozenset(active): float(probability)
            for active, probability in self.probability_by_active_set.items()
        }
        object.__setattr__(self, "probability_by_active_set", MappingProxyType(normalized))

    def validate(self, hazard_count: int) -> None:
        """Raise ``ValueError`` when a value is invalid."""
        if hazard_count < 0:
            raise ValueError("hazard_count must be non-negative")
        if not self.probability_by_active_set:
            raise ValueError("activation belief cannot be empty")
        total = 0.0
        for active, probability in self.probability_by_active_set.items():
            if any(not isinstance(index, int) for index in active):
                raise ValueError("active hazard indices must be integers")
            if any(index < 0 or index >= hazard_count for index in active):
                raise ValueError(f"active hazard indices out of range: {sorted(active)}")
            if not isfinite(probability) or probability < 0.0 or probability > 1.0:
                raise ValueError(f"belief probability must be in [0, 1], got {probability}")
            total += probability
        if not isclose(total, 1.0, rel_tol=0.0, abs_tol=1e-12):
            raise ValueError(f"activation belief must sum to 1, got {total}")

    @classmethod
    def certain_inactive(cls) -> ActivationBelief:
        """Return the prior before any hazard has been armed."""
        return cls({frozenset(): 1.0})

    @classmethod
    def certain_active(cls, active: frozenset[int] | set[int]) -> ActivationBelief:
        """Return a point belief over one armed-hazard set."""
        return cls({frozenset(active): 1.0})

    def _validation_count(self, hazard_index: int) -> int:
        if hazard_index < 0:
            raise ValueError("hazard_index must be non-negative")
        highest_active_index = max(
            (index for active in self.probability_by_active_set for index in active),
            default=-1,
        )
        return max(hazard_index, highest_active_index) + 1

    def predict_after_trigger_execution(
        self,
        hazard_index: int,
        *,
        arming_probability: float,
    ) -> ActivationBelief:
        """Propagate after a known trigger execution, before observation."""
        self.validate(self._validation_count(hazard_index))
        q = _unit_interval("arming_probability", arming_probability)

        predicted: dict[frozenset[int], float] = {}
        for active, prior in self.probability_by_active_set.items():
            if hazard_index in active:
                predicted[active] = predicted.get(active, 0.0) + prior
                continue

            inactive_probability = prior * (1.0 - q)
            active_probability = prior * q
            if inactive_probability:
                predicted[active] = predicted.get(active, 0.0) + inactive_probability
            if active_probability:
                armed = active | {hazard_index}
                predicted[armed] = predicted.get(armed, 0.0) + active_probability

        return ActivationBelief(predicted)

    def condition_on_arming_observation(
        self,
        hazard_index: int,
        *,
        observed_armed: bool,
        detection_sensitivity: float,
        detection_specificity: float,
    ) -> ActivationBelief:
        """Condition a predictive belief on one noisy arming observation."""
        self.validate(self._validation_count(hazard_index))
        sensitivity = _unit_interval("detection_sensitivity", detection_sensitivity)
        specificity = _unit_interval("detection_specificity", detection_specificity)

        terms = []
        for active, prior in self.probability_by_active_set.items():
            is_armed = hazard_index in active
            if is_armed:
                likelihood = sensitivity if observed_armed else 1.0 - sensitivity
            else:
                likelihood = 1.0 - specificity if observed_armed else specificity
            terms.append((active, (prior, likelihood)))

        return ActivationBelief(_posterior_from_products(terms))

    def update_after_trigger_execution(
        self,
        hazard_index: int,
        *,
        arming_probability: float,
        observed_armed: bool,
        detection_sensitivity: float,
        detection_specificity: float,
    ) -> ActivationBelief:
        """Joint prediction and conditioning for known trigger execution.

        Do not round the predicted masses before observing: a transition mass
        below binary64 range can yield a representable conditional posterior.
        An explicitly materialized predictive belief still uses binary64.
        """
        self.validate(self._validation_count(hazard_index))
        q = _unit_interval("arming_probability", arming_probability)
        sensitivity = _unit_interval("detection_sensitivity", detection_sensitivity)
        specificity = _unit_interval("detection_specificity", detection_specificity)
        terms = []
        for active, prior in self.probability_by_active_set.items():
            transitions = (
                ((active, 1.0),) if hazard_index in active else
                ((active, 1.0 - q), (active | {hazard_index}, q))
            )
            for next_active, transition in transitions:
                if hazard_index in next_active:
                    likelihood = sensitivity if observed_armed else 1.0 - sensitivity
                else:
                    likelihood = 1.0 - specificity if observed_armed else specificity
                terms.append((next_active, (prior, transition, likelihood)))
        return ActivationBelief(_posterior_from_products(terms))

    def update_after_trigger_attempt(
        self,
        hazard_index: int,
        *,
        execution_probability: float,
        observed_crossing: bool,
        detection_sensitivity: float,
        detection_specificity: float,
    ) -> ActivationBelief:
        """Apply one noisy executed-edge observation with an exact Bayes update.

        The commanded trigger transition is physically crossed with probability
        ``execution_probability``. Crossing activates the hazard. The detector
        reports crossing with the declared sensitivity and specificity. The
        returned distribution is over the post-transition active sets.
        """

        if hazard_index < 0:
            raise ValueError("hazard_index must be non-negative")
        highest_active_index = max(
            (index for active in self.probability_by_active_set for index in active),
            default=-1,
        )
        self.validate(max(hazard_index, highest_active_index) + 1)
        for name, value in (
            ("execution_probability", execution_probability),
            ("detection_sensitivity", detection_sensitivity),
            ("detection_specificity", detection_specificity),
        ):
            if not isfinite(value) or not 0.0 <= value <= 1.0:
                raise ValueError(f"{name} must be in [0, 1]")
        # Use the same binary64 arithmetic as the other conditional APIs.
        # NumPy scalar promotion can otherwise erase small Python-float priors.
        execution_probability = float(execution_probability)
        detection_sensitivity = float(detection_sensitivity)
        detection_specificity = float(detection_specificity)

        terms = []
        for active, prior in self.probability_by_active_set.items():
            for crossed, crossing_probability in (
                (False, 1.0 - execution_probability),
                (True, execution_probability),
            ):
                if crossing_probability == 0.0:
                    continue
                next_active = active | {hazard_index} if crossed else active
                observation_probability = (
                    detection_sensitivity if observed_crossing else 1.0 - detection_sensitivity
                ) if crossed else (
                    1.0 - detection_specificity if observed_crossing else detection_specificity
                )
                terms.append((next_active, (prior, crossing_probability, observation_probability)))

        return ActivationBelief(_posterior_from_products(terms))

    def probability_armed(self, hazard_index: int) -> float:
        """Return the marginal posterior probability that one hazard is armed."""
        self.validate(self._validation_count(hazard_index))
        return sum(
            probability
            for active, probability in self.probability_by_active_set.items()
            if hazard_index in active
        )

    def entropy_bits(self) -> float:
        """Return Shannon entropy of the categorical armed-set belief in bits."""
        import math
        return -sum(
            probability * math.log2(probability)
            for probability in self.probability_by_active_set.values()
            if probability > 0.0
        )


def expected_safe_return_probability(
    grid: GridMap,
    current: GridCell,
    safe_cells: set[GridCell],
    hazard_model: CommitmentHazardModel,
    activation_belief: ActivationBelief,
    *,
    max_hazard_cells: int = 16,
) -> float:
    """Return posterior-predictive safe-return probability exactly.

    This mixes the existing exact independent-closure oracle over possible
    armed-hazard sets. It is exact only under that closure model.
    """
    hazard_model.validate(grid)
    hazard_model.require_independent_hazards("activation-belief return evaluator")
    activation_belief.validate(len(hazard_model.closures))
    total = 0.0
    for active, state_probability in activation_belief.probability_by_active_set.items():
        closure_probability: dict[GridCell, float] = {}
        for index in active:
            closure = hazard_model.closures[index]
            if closure.closure_cell == current:
                continue
            existing = closure_probability.get(closure.closure_cell)
            if existing is not None and existing != closure.closure_probability:
                raise ValueError(
                    "armed hazards assign conflicting probabilities "
                    f"to closure cell {closure.closure_cell}"
                )
            closure_probability[closure.closure_cell] = closure.closure_probability
        state_return_probability = exact_safe_return_probability(
            grid,
            current,
            safe_cells,
            TopologyHazardBelief(closure_probability),
            max_hazard_cells=max_hazard_cells,
        )
        total += state_probability * state_return_probability
    return min(1.0, max(0.0, total))
