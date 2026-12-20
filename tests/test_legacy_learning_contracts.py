import pytest
from core.continual_learning import ContinualLearner
from core.emotion_aware_policy import EmotionAwarePolicy
from core.failure_taxonomy import classify_failure_reason, FAIL_OTHER, FAIL_NO_PATH_GEOMETRY


def test_learning_requires_new_observation():
    learner = ContinualLearner()
    for _ in range(3):
        learner.record_cycle(dict(drift=0., failure_rate=0., heuristic_regret=0.), False)
    first = learner.learn().learned_lambda
    assert learner.learn().learned_lambda == first


@pytest.mark.parametrize("value", [-1, 2, float("nan")])
def test_invalid_metrics(value):
    learner = ContinualLearner()
    with pytest.raises(ValueError):
        learner.record_cycle(dict(drift=value, failure_rate=0., heuristic_regret=0.), False)
    assert not learner.history


def test_invalid_history():
    with pytest.raises(ValueError):
        ContinualLearner(history_size=2)


def test_invalid_emotion_lambda():
    with pytest.raises(ValueError):
        EmotionAwarePolicy().compute_lambda_and_safe_mode(float("nan"), "neutral")


def test_unknown_failure_is_not_geometry():
    assert classify_failure_reason("no path") == FAIL_OTHER
    assert classify_failure_reason("no path in free-space geometry") == FAIL_NO_PATH_GEOMETRY
