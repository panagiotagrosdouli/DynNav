from __future__ import annotations

import pytest

from dynnav_nav2_benchmark.multi_hazard_configuration import inject_multi_hazard_parameters
from dynnav_nav2_benchmark.multi_hazard_runtime import (
    ClosureEvent,
    CornerCrossingBound,
    JointExecutionModel,
    JointOutcome,
    MultiHazardRuntime,
    Trigger,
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


BOUND = CornerCrossingBound(max_speed_mps=.5, resolution_m=.05)
STEP_NS = 36_000_000


def crossing(a, b, *, elapsed=STEP_NS, bound=BOUND, a_xy=(0., 0.), b_xy=(.005, .005)):
    state = MultiHazardRuntime(model(), 0., bound)
    state.observe(a, 0, a_xy)
    assert state.observe(b, elapsed, b_xy) is None
    return state


def test_bounded_corner_crossing_is_recorded_and_activates_nothing():
    state = crossing((6, 6), (7, 7))
    assert state.corner_crossings == [((6, 6), (7, 7))]
    assert not state.failures and not state.gaps and state.active_mask == 0
    assert state.observe((8, 7), 2 * STEP_NS, (.01, .01)) == "7:7>8:7"


@pytest.mark.parametrize("a,b", [((1, 0), (2, 1)), ((1, 1), (2, 0)), ((3, 1), (4, 0))])
def test_corner_touching_a_trigger_edge_still_invalidates(a, b):
    assert crossing(a, b).failures == ["sampling_gap"]


@pytest.mark.parametrize("changes", [
    {"elapsed": 100_000_000},          # could have travelled a whole cell
    {"b_xy": (.04, .04)},              # measured jump exceeds the speed bound
    {"b_xy": None}, {"bound": None},   # no metric evidence, or first protocol
])
def test_unbounded_corner_crossing_still_invalidates(changes):
    assert crossing((6, 6), (7, 7), **changes).failures == ["sampling_gap"]


def test_longer_gaps_are_never_excused():
    assert crossing((6, 6), (8, 7)).failures == ["sampling_gap"]
    assert crossing((6, 6), (8, 6)).failures == ["sampling_gap"]
