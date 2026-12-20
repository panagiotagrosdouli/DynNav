import math

import pytest

from dynnav.prediction import (
    ConstantVelocityRiskPredictor,
    MovingRiskSource,
    PredictiveRiskMap,
    StaticRiskPredictor,
)


def test_prediction_package_exports_usable_predictors():
    risk_map = ConstantVelocityRiskPredictor(
        [MovingRiskSource(position=(1.0, 1.0), velocity=(1.0, 0.0), radius=0.5)]
    ).predict(width=4, height=3, horizon=2)

    assert risk_map.risk_at((1, 1), 0) == pytest.approx(1.0)
    assert risk_map.risk_at((2, 1), 1) == pytest.approx(1.0)
    assert risk_map.risk_at((0, 0), 0) < risk_map.risk_at((1, 1), 0)


def test_static_predictor_replicates_risk_through_time():
    risk_map = StaticRiskPredictor({(0, 1): 0.7}).predict(2, 2, 2)

    assert [risk_map.risk_at((0, 1), step) for step in range(3)] == [0.7, 0.7, 0.7]
    assert risk_map.risk_at((1, 1), 2) == 0.0


@pytest.mark.parametrize(
    "kwargs",
    [
        {"position": (0.0, 0.0), "risk": math.inf},
        {"position": (0.0, 0.0), "radius": 0.0},
        {"position": (0.0, 0.0), "velocity": (math.nan, 0.0)},
    ],
)
def test_moving_source_rejects_non_finite_or_invalid_values(kwargs):
    with pytest.raises(ValueError):
        MovingRiskSource(**kwargs)


def test_predictive_map_rejects_bool_and_non_finite_inputs():
    with pytest.raises(ValueError):
        PredictiveRiskMap(True, 2, 1)
    with pytest.raises(ValueError):
        PredictiveRiskMap(2, 2, 1, default_risk=math.nan)
    with pytest.raises(ValueError):
        PredictiveRiskMap(2, 2, 1, {2: {(0, 0): 0.2}})


def test_path_metrics_validate_empty_path_start_time():
    risk_map = PredictiveRiskMap(2, 2, 1)
    with pytest.raises(ValueError):
        risk_map.max_risk_along([], start_time=-1)
    with pytest.raises(ValueError):
        risk_map.mean_risk_along([], start_time=True)
