import math
import pytest
from proximity_core import forecast, latest_prior


def test_approaching():
    r=forecast((0,0),(3,0),(.5,0),(2.5,0))
    assert r['persistence_m']==2
    assert r['velocity_m']==0
    assert r['velocity_below_threshold'] and not r['persistence_below_threshold']
    assert r['actuation_commanded'] is False


def test_common_translation():
    r=forecast((0,0),(3,0),(1,1),(4,1))
    assert r['velocity_m']==r['persistence_m']==3


def test_latest_prior_excludes_future_and_old():
    samples=[(1,0,0),(1.49,1,1),(1.51,2,2)]
    assert latest_prior(samples,1.5)==(1,1)
    assert latest_prior(samples,1.4) is None
    assert latest_prior(samples,.5) is None


@pytest.mark.parametrize('bad',[float('nan'),float('inf'),0,-1])
def test_invalid_step(bad):
    with pytest.raises(ValueError):
        forecast((0,0),(1,0),(0,0),(1,0),step_s=bad)


def test_invalid_pose():
    with pytest.raises(ValueError):
        forecast((float('nan'),0),(1,0),(0,0),(1,0))
