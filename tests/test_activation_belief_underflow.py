"""Bayesian conditioning on rare evidence with representable posteriors."""

import math
from fractions import Fraction
from random import Random

import numpy as np
import pytest

from dynnav.activation_belief import ActivationBelief


@pytest.mark.parametrize("small", [1e-300, math.ulp(0.0)])
def test_rare_conditioning_preserves_relative_mass(small):
    prior = ActivationBelief({frozenset(): 1., frozenset({0}): small,
                              frozenset({0, 1}): 2 * small})
    posterior = prior.condition_on_arming_observation(
        0, observed_armed=True, detection_sensitivity=1e-100 if small == 1e-300 else .5,
        detection_specificity=1.,
    )
    assert posterior.probability_by_active_set == pytest.approx({
        frozenset({0}): 1 / 3, frozenset({0, 1}): 2 / 3,
    })
    posterior.validate(2)


@pytest.mark.parametrize("mode", ["attempt", "execution"])
def test_positive_evidence_below_binary64_range(mode):
    prior = ActivationBelief.certain_inactive()
    posterior = update(prior, mode, 1e-250, True, 1e-250, 1.)
    assert posterior.probability_by_active_set == {frozenset({0}): 1.}


def test_joint_execution_update_does_not_discard_rare_transition_before_observation():
    prior = ActivationBelief({frozenset(): 1., frozenset({1}): 1e-300})
    posterior = update(prior, "execution", 1e-100, True, 1., 1.)
    # The rare predicted transition has mass 1e-400, but conditioning on
    # the observed arming amplifies it to a representable 1e-300.
    assert posterior.probability_by_active_set[frozenset({0, 1})] == pytest.approx(
        1e-300, rel=1e-12, abs=0,
    )
    posterior.validate(2)


@pytest.mark.parametrize("mode", ["condition", "attempt", "execution"])
def test_truly_impossible_observations_still_raise(mode):
    with pytest.raises(ValueError, match="zero probability"):
        update(ActivationBelief.certain_inactive(), mode, .5, True, 0., 1.)


def update(prior, mode, q, observed, sens, spec):
    sensor = dict(detection_sensitivity=sens, detection_specificity=spec)
    if mode == "condition":
        return prior.condition_on_arming_observation(0, observed_armed=observed, **sensor)
    if mode == "attempt":
        return prior.update_after_trigger_attempt(
            0, execution_probability=q, observed_crossing=observed, **sensor,
        )
    return prior.update_after_trigger_execution(
        0, arming_probability=q, observed_armed=observed, **sensor,
    )


def reference(prior, mode, q, observed, sens, spec):
    """Independent exact enumeration of prior, transition and observation."""
    q, sens, spec = map(Fraction, (q, sens, spec))
    masses = {}
    for active, p in prior.items():
        for crossed, prob in ((False, 1 - q), (True, q)) if mode != "condition" else ((False, Fraction(1)),):
            target = active | {0} if crossed else active
            latent = crossed if mode == "attempt" else 0 in target
            positive = sens if latent else 1 - spec
            mass = Fraction(p) * prob * (positive if observed else 1 - positive)
            if mass:
                masses[target] = masses.get(target, Fraction(0)) + mass
    total = sum(masses.values(), Fraction(0))
    return {state: float(mass / total) for state, mass in masses.items()} if total else None


@pytest.mark.parametrize("mode", ["condition", "attempt", "execution"])
def test_extreme_and_ordinary_posteriors_against_fraction(mode):
    states = (frozenset(), frozenset({0}), frozenset({1}), frozenset({0, 1}))
    values = (0., math.ulp(0.), 1e-300, 1e-160, 1e-20, .125, .5, .875, 1.)
    for seed in range(100):
        rng = Random(seed)
        raw = [1., *(rng.choice(values) for _ in range(3))]
        rng.shuffle(raw)
        total = math.fsum(raw)
        prior = {state: weight / total for state, weight in zip(states, raw, strict=False)}
        q, sens, spec = (rng.choice(values) for _ in range(3))
        for observed in (False, True):
            want = reference(prior, mode, q, observed, sens, spec)
            if want is None:
                with pytest.raises(ValueError, match="zero probability"):
                    update(ActivationBelief(prior), mode, q, observed, sens, spec)
                continue
            got = update(ActivationBelief(prior), mode, q, observed, sens, spec)
            got.validate(2)
            for state in states:
                assert math.isclose(got.probability_by_active_set.get(state, 0.),
                                    want.get(state, 0.), rel_tol=1e-12,
                                    abs_tol=math.ulp(0.)), (mode, seed, observed, state)


@pytest.mark.parametrize("dtype", [np.float16, np.float32, np.float64])
@pytest.mark.parametrize("small", [1e-300, math.ulp(0.0)])
@pytest.mark.parametrize("observed", [True, False])
def test_attempt_scalar_dtype_does_not_narrow_prior(dtype, small, observed):
    prior = ActivationBelief({frozenset(): 1., frozenset({1}): small})
    posterior = prior.update_after_trigger_attempt(
        0, execution_probability=dtype(.5), observed_crossing=observed,
        detection_sensitivity=dtype(.25 if observed else 1.),
        detection_specificity=dtype(1. if observed else .25),
    )
    rare_state = frozenset({0, 1} if observed else {1})
    assert posterior.probability_by_active_set.get(rare_state, 0.) == small
    posterior.validate(2)
