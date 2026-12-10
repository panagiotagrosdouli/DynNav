import numpy as np
import pytest
from lilocbench_common_core import windows, upper_quantile, conservative_mask, spatial_cvar, coverage


def test_rotated_odom_frames():
    t=np.arange(0,12.01,.05)
    g=np.column_stack((t,t,np.zeros(len(t)),np.zeros(len(t))))
    o=np.column_stack((t,np.full(len(t),10.),20+t,np.full(len(t),np.pi/2)))
    r,n=windows(o,g)
    assert len(r)==n and len(r)>0
    assert np.max(r[:,4])<1e-10
    assert np.allclose(r[:,1],1)


def test_future_features_unchanged():
    t=np.arange(0,10.01,.05)
    g=np.column_stack((t,t,np.zeros(len(t)),np.zeros(len(t))))
    o=g.copy(); changed=o.copy(); changed[changed[:,0]>1,1]+=3
    r,_=windows(o,g); q,_=windows(changed,g)
    assert np.array_equal(r[0,:4],q[0,:4])
    assert q[0,4]>r[0,4]


def test_duplicate_timestamps_reject():
    a=np.zeros((4,4))
    with pytest.raises(ValueError): windows(a,a)


def test_quantile_finite_sample():
    assert upper_quantile(np.arange(19))==18
    with pytest.raises(ValueError): upper_quantile(np.arange(18))
    with pytest.raises(ValueError): upper_quantile([np.nan])


def test_mask_border_unknown_and_monotonic():
    f=np.ones((7,7),bool);f[3,3]=False
    a=conservative_mask(f,.2,.1); b=conservative_mask(f,.2,.3)
    assert np.all(~b|a) and not a[0].any() and not a[3,2]
    assert np.array_equal(conservative_mask(f,.2,0),f)
    with pytest.raises(ValueError): conservative_mask(f,.2,-1)


def test_cvar_fractional_tail():
    assert spatial_cvar([.1,.2,.9],.5)==pytest.approx((.9+.5*.2)/1.5)
    assert spatial_cvar([.1,.2,.9],.9)==pytest.approx(.9)
    with pytest.raises(ValueError): spatial_cvar([1.1])


def test_coverage_and_invalid():
    assert coverage([0,2],[1,1])['coverage']==.5
    with pytest.raises(ValueError): coverage([0],[-1])
