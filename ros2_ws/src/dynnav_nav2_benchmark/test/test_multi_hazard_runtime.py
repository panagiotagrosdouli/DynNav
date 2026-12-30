from __future__ import annotations

import pytest

from dynnav_nav2_benchmark.multi_hazard_configuration import inject_multi_hazard_parameters
from dynnav_nav2_benchmark.multi_hazard_runtime import (
    ClosureEvent,
    JointExecutionModel,
    JointOutcome,
    MultiHazardRuntime,
    Trigger,
    UnobservedMotionBound,
    paired_uniform,
)

A, B = (2, 0), (2, 2)
EVENTS = (ClosureEvent(A, "blocker_a", .9), ClosureEvent(B, "blocker_b", .9))
TRIGGERS = (Trigger(((1, 0), (2, 0)), A), Trigger(((2, 0), (3, 0)), B),
            Trigger(((3, 0), (4, 0)), A))


def model(law="positive"):
    outcomes = {
        "positive": (JointOutcome(frozenset(), .5), JointOutcome(frozenset({A, B}), .5)),
        "negative": (JointOutcome(frozenset({A}), .5), JointOutcome(frozenset({B}), .5)),
        "independent": tuple(JointOutcome(frozenset(x), .25) for x in ((), (A,), (B,), (A, B))),
    }
    return JointExecutionModel(EVENTS, TRIGGERS, outcomes[law])


@pytest.mark.parametrize("law", ["positive", "negative", "independent"])
def test_joint_sample_once_and_marginals(law):
    m = model(law)
    assert m.marginals() == {A: .5, B: .5}
    assert m.sample(0.) == m.outcomes[0]
    assert m.sample(.9999999999999999) == m.outcomes[-1]
    draws = [paired_uniform(42, "fixture", i) for i in range(1000)]
    assert all(0 <= u < 1 for u in draws)
    assert len(set(draws)) == 1000
    assert draws == [paired_uniform(42, "fixture", i) for i in range(1000)]


def test_repeated_triggers_share_one_blocker_and_require_observation():
    state = MultiHazardRuntime(model(), .75)
    for i, cell in enumerate(((1,0),(2,0),(3,0),(4,0))):
        state.observe(cell, i)
    assert state.active_mask == 7
    assert state.required_blockers == {A,B}
    assert state.ready({A:.8,B:.8}) == ()
    assert [e.cell for e in state.ready({A:1.,B:.8})] == [A]
    state.begin_command(A, 1.)
    state.acknowledge_command(A, True)
    assert not state.report()["valid_trial"]
    assert [e.cell for e in state.ready({A:1.,B:1.})] == [B]
    state.acknowledge_observation(A, 3, 2)
    state.begin_command(B, 1.)
    state.acknowledge_command(B, True)
    state.acknowledge_observation(B, 2, 2)
    assert state.report()["valid_trial"]
    assert state.ready({A:1.,B:1.}) == ()
    with pytest.raises(ValueError, match="repeated"):
        state.begin_command(A, 1.)


def test_partial_activation_and_negative_dependence():
    state = MultiHazardRuntime(model("negative"), .75)
    assert state.latent_cells == {B}
    state.observe((1,0), 0)
    state.observe((2,0), 1)
    assert state.active_cells == {A}
    assert not state.required_blockers
    assert state.report()["valid_trial"]
    state.observe((3,0), 2)
    assert state.required_blockers == {B}
    assert not state.report()["valid_trial"]


def test_no_interpolation_and_no_reverse_activation():
    state = MultiHazardRuntime(model(), .75)
    assert state.observe((2,0), 0) is None
    assert state.observe((1,0), 1) == "2:0>1:0"
    assert state.active_mask == 0
    assert state.observe((4,0), 2) is None
    assert state.active_mask == 0 and not state.report()["valid_trial"]
    assert state.observe((3,0), 3) is None
    assert state.ready({A:1.,B:1.}) == ()


@pytest.mark.parametrize("stamp,cell,reason", [(0,(2,0),"conflicting_observation_stamp"),
                                                (-1,(2,0),"invalid_observation")])
def test_bad_observations_fail_closed(stamp, cell, reason):
    state = MultiHazardRuntime(model(), .75)
    state.observe((1,0), 0)
    state.observe(cell, stamp)
    assert reason in state.failures
    assert state.active_mask == 0
    assert not state.report()["valid_trial"]


def test_repeated_stamp_and_nonmonotonic_stamp():
    state = MultiHazardRuntime(model(), .75)
    state.observe((1,0), 10)
    assert state.observe((1,0), 10) is None
    assert not state.failures
    assert state.observe((2,0), 9) is None
    assert state.failures == ["nonmonotonic_observation"]


def test_failed_injection_and_unobserved_blocker_not_valid():
    state = MultiHazardRuntime(model(), .75)
    state.observe((1,0),0)
    state.observe((2,0),1)
    with pytest.raises(ValueError, match="clearance"):
        state.begin_command(A, .1)
    state.begin_command(A, 1.)
    state.acknowledge_command(A, False)
    assert state.ready({A:1.}) == ()
    assert not state.report()["valid_trial"]
    state = MultiHazardRuntime(model(), .75)
    state.observe((1,0),0)
    state.observe((2,0),1)
    state.begin_command(A, 1.)
    state.acknowledge_command(A, True)
    state.acknowledge_observation(A, 0, 3)
    assert not state.report()["valid_trial"]


def test_invalid_joint_contracts():
    for outcomes in (
        (JointOutcome(frozenset({A}), .9),),
        (JointOutcome(frozenset({(9,9)}), 1.),),
        (JointOutcome(frozenset({A}), .5), JointOutcome(frozenset({A}), .5)),
        (JointOutcome(frozenset({A}), float("nan")),),
    ):
        with pytest.raises(ValueError):
            JointExecutionModel(EVENTS, TRIGGERS, outcomes).validate()
    with pytest.raises(ValueError, match="duplicate trigger"):
        JointExecutionModel(EVENTS, TRIGGERS+(TRIGGERS[0],), model().outcomes).validate()


def test_nav2_configuration_isolates_dependence():
    base={"planner_server":{"ros__parameters":{"planner_plugins":["GridBased"],"GridBased":{},"x":1}}}
    cfg = inject_multi_hazard_parameters(
        base, model=model(), safe_cells=((0, 0),), recoverability_weight=8., hard_floor=.9
    )
    p=cfg["planner_server"]["ros__parameters"]
    a,b=p["DynNavIndependent"],p["DynNavCorrelated"]
    assert a["history_hazards"] == "1:0>2:0@2:0@0.5;2:0>3:0@2:2@0.5;3:0>4:0@2:0@0.5"
    assert b["history_joint_outcomes"] == "none@0.5;2:0,2:2@0.5"
    assert a["history_joint_outcomes"] == ""
    assert {k:v for k,v in a.items() if k!="history_joint_outcomes"} == {
        k:v for k,v in b.items() if k!="history_joint_outcomes"}
    assert p["x"] == 1
    assert base["planner_server"]["ros__parameters"]["planner_plugins"] == ["GridBased"]


# Triggers lie on row 0 between cells 1 and 4: x from 0.05 m to 0.25 m, y near 0.025 m.
BOUND = UnobservedMotionBound(.5, .05, .25, 0., 0., .05)
STEP_NS = 36_000_000


def centre(cell):
    return ((cell[0] + .5) * .05, (cell[1] + .5) * .05)


def skip(a, b, *, elapsed=STEP_NS, bound=BOUND, a_xy=None, b_xy="b"):
    a_xy = a_xy or centre(a)
    b_xy = (a_xy[0] + .004, a_xy[1] + .004) if b_xy == "b" else b_xy
    state = MultiHazardRuntime(model(), 0., bound)
    state.observe(a, 0, a_xy)
    assert state.observe(b, elapsed, b_xy) is None
    return state


def test_gap_far_from_every_trigger_is_recorded_and_activates_nothing():
    state = skip((26, 26), (27, 27))
    assert state.harmless_gaps == [((26, 26), (27, 27))]
    assert not state.failures and not state.gaps and state.active_mask == 0
    assert state.observe((28, 27), 2 * STEP_NS, centre((28, 27))) == "27:27>28:27"


@pytest.mark.parametrize("a,b", [((1, 0), (2, 1)), ((1, 1), (2, 0)), ((3, 1), (4, 0))])
def test_gap_within_reach_of_a_trigger_still_invalidates(a, b):
    assert skip(a, b).failures == ["sampling_gap"]


def test_reach_grows_with_time():
    # A detour over the nearest edge is at least 0.155 m; the reach is 0.068 m
    # after 36 ms and 0.175 m after 250 ms.
    assert not skip((3, 2), (4, 3)).failures
    assert skip((3, 2), (4, 3), elapsed=250_000_000).failures == ["sampling_gap"]


@pytest.mark.parametrize("changes", [
    {"elapsed": 300_000_000},          # longer than any accepted interval
    {"b_xy": (1.5, 1.5)},              # measured jump exceeds the bound
    {"b_xy": None}, {"bound": None},   # no metric evidence, or first protocol
])
def test_unbounded_gap_still_invalidates(changes):
    assert skip((26, 26), (27, 27), **changes).failures == ["sampling_gap"]


@pytest.mark.parametrize("seed", range(5))
def test_exclusion_is_sound_for_sampled_paths(seed):
    """No path within the speed limit may cross a trigger that the bound excludes."""
    import math
    import random

    rng = random.Random(seed)
    trigger = ((1, 0), (2, 0))
    checked = 0
    for _ in range(20000):
        a = (rng.uniform(.03, .17), rng.uniform(-.05, .1))
        elapsed = rng.randrange(10_000_000, 250_000_000)
        on_edge = (.1, rng.uniform(0., .05))
        b = (rng.uniform(.03, .17), rng.uniform(-.05, .1))
        if math.dist(a, on_edge) + math.dist(on_edge, b) <= .5 * elapsed / 1e9:
            checked += 1
            assert not BOUND.excludes(trigger, elapsed, a, b)
    assert checked > 50
