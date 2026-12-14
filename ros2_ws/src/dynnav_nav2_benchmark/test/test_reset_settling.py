from dynnav_nav2_benchmark.reset_settling import ResetSettlingGate


def test_pre_reset_and_duplicate_stamps_do_not_settle():
    g = ResetSettlingGate(0., 0., .4, 100, stable_duration_ns=10, max_age_ns=5)
    assert not g.observe(0., 0., 100, 100)
    assert not g.observe(0., 0., 101, 101)
    assert not g.observe(0., 0., 101, 102)
    assert not g.observe(0., 0., 111, 111)
    assert g.observe(0., 0., 112, 112)


def test_pose_jump_restarts_settling_window():
    g = ResetSettlingGate(0., 0., .4, 0, stable_duration_ns=10, max_age_ns=5)
    assert not g.observe(.1, 0., 1, 1)
    assert not g.observe(.1, 0., 5, 5)
    assert not g.observe(-.1, 0., 12, 12)
    assert not g.observe(-.1, 0., 15, 15)
    assert g.observe(-.1, 0., 22, 22)


def test_reject_outside_tolerance_and_stale_or_future_pose():
    g = ResetSettlingGate(0., 0., .4, 0, stable_duration_ns=10, max_age_ns=5)
    assert not g.observe(0., 0., 1, 10)
    assert not g.observe(0., 0., 12, 11)
    assert not g.observe(0., 0., 13, 13)
    assert not g.observe(.5, 0., 18, 18)
    assert not g.observe(0., 0., 23, 23)
    assert not g.observe(0., 0., 27, 27)
    assert g.observe(0., 0., 33, 33)
