"""Synthetic model/schema parity tests executed in the native ROS2 environment."""
import numpy as np
import pytest

pytest.importorskip('rclpy')
pytest.importorskip('rosbags')
from eval_cross_session_calibration import evaluate
from ros2_real_session_calibration import RADIUS_KEYS, FrozenModel, validate_request, validate_response


def rows(offset):
    t=np.arange(100,dtype=float)*2+offset
    a=np.linspace(.05,.5,100)
    return np.column_stack((t,a,.5*a,.25*a,.02+.12*a,np.zeros(100),np.zeros(100)))


def test_model_matches_current_offline_reference():
    train,test=rows(1),rows(1000)
    _,reference=evaluate(train,test)
    model=FrozenModel(train)
    for i,row in enumerate(test):
        result=model.predict(row[1:4].tolist())
        assert set(result)==RADIUS_KEYS==set(reference)
        for key,value in result.items():
            assert value==pytest.approx(reference[key][i],rel=1e-10,abs=1e-12)


def test_reject_request_with_truth_or_invalid_identity():
    request=dict(query_id=1,stamp_s=100.,past_motion=[.1,.2,.3])
    assert validate_request(request)==request
    for bad in (dict(request,observed_error_m=.2),dict(request,query_id=True),
                dict(request,stamp_s=float("nan")),dict(request,past_motion=[True,0.,0.])):
        with pytest.raises(ValueError):
            validate_request(bad)


def test_response_requires_exact_finite_radii_and_no_actuation():
    request=dict(query_id=1,stamp_s=100.,past_motion=[.1,.2,.3])
    response=dict(query_id=1,stamp_s=100.,radii_m=dict.fromkeys(RADIUS_KEYS,.5),
                  scope="recorded_dataset_diagnostic",actuation_commanded=False)
    assert validate_response(response,request)==response
    for bad in (dict(response,query_id=2),dict(response,actuation_commanded=0),
                dict(response,radii_m=dict.fromkeys(RADIUS_KEYS,float("nan")))):
        with pytest.raises(ValueError):
            validate_response(bad,request)
