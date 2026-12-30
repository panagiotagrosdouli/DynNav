"""Abduction must invert the SCM and the anomaly ranking must find the fault."""

import sys
from pathlib import Path

import numpy as np
import pytest

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE), str(BASE / "experiments")]

from causal_risk import NavigationSCM  # noqa: E402
from eval_root_cause_recovery import CAUSES, evaluate  # noqa: E402


def test_abduction_recovers_the_injected_noise():
    scm, rng = NavigationSCM(), np.random.default_rng(0)
    noise = {name: float(rng.standard_normal()) for name in scm.nodes}
    recovered = scm.abduct_noise(scm.observational_query(noise))
    assert recovered == pytest.approx(noise)


@pytest.mark.parametrize("cause", CAUSES)
@pytest.mark.parametrize("sign", [-1, 1])
def test_single_fault_is_ranked_first(cause, sign):
    scm = NavigationSCM()
    values = scm.observational_query({cause: sign * 4.0})
    assert scm.mechanism_anomaly_ranking(values)[0][0] == cause


def test_recovery_beats_the_other_rankings_and_degrades_with_measurement_noise():
    clean = {r["method"]: r["top1_accuracy"] for r in evaluate(500, 1, (3.0, 6.0), 0.0)}
    noisy = {r["method"]: r["top1_accuracy"] for r in evaluate(500, 1, (3.0, 6.0), 0.1)}
    best_other = max(v for k, v in clean.items() if k != "mechanism_anomaly")
    assert clean["mechanism_anomaly"] > 0.95 > best_other + 0.3
    assert clean["mechanism_anomaly"] > noisy["mechanism_anomaly"] > best_other


def test_incomplete_observation_is_rejected():
    with pytest.raises(ValueError, match="every node"):
        NavigationSCM().mechanism_anomaly_ranking({"collision": 1.0})
