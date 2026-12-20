import pytest
from core.self_healing_policy import SelfHealingPolicy, SelfHealingConfig
from core.learning_language_safety import LearningLanguageSafetyPolicy
from core.navigation_controller import NavigationController, RobotMetrics
from core.abstract_planner import AbstractPlanner


def metrics(**changes):
    return dict(drift=0., calibration_error=0., heuristic_regret=0., failure_rate=0.) | changes


@pytest.mark.parametrize("value", [float("nan"), -1, 2])
def test_invalid_metric(value):
    policy = SelfHealingPolicy()
    with pytest.raises(ValueError):
        policy.evaluate(1, metrics(drift=value))
    assert policy.current_lambda == 1


def test_missing_metric():
    with pytest.raises(KeyError):
        SelfHealingPolicy().evaluate(1, {})


def test_safe_mode_during_cooldown():
    policy = SelfHealingPolicy()
    policy.evaluate(1, metrics(failure_rate=0.8))
    decision = policy.evaluate(2, metrics(failure_rate=0.8))
    assert decision.safe_mode and not decision.trigger


def test_initial_lambda_bounded():
    assert SelfHealingPolicy(SelfHealingConfig(min_lambda=2, max_lambda=3)).current_lambda == 2


def test_neutral_words_do_not_mask_hazard():
    assert LearningLanguageSafetyPolicy().evaluate("unsafe slippery floor").risk_scale > 1


def test_supervisor_invalid_metrics_do_not_advance_step():
    controller = NavigationController(AbstractPlanner())
    with pytest.raises(ValueError):
        controller.update(RobotMetrics(drift=float("nan")), None)
    assert controller.step == 0
