from pathlib import Path

import pytest

from dynnav_nav2_benchmark.joint_history_runtime import (
    Event,
    JointRuntime,
    compile_model,
    inject_parameters,
    load_pilot,
    paired_draw,
    sample_outcome,
    validate_law,
)


EVENTS=(Event("a","first",((0,0),(1,0)),(0,0),.5),
        Event("b","second",((1,0),(2,0)),(2,1),.5))
LAW=((frozenset(),.5),(frozenset({"a","b"}),.5))


def test_joint_draw_is_shared_and_never_resampled():
    assert sample_outcome(EVENTS,LAW,.49)==frozenset()
    assert sample_outcome(EVENTS,LAW,.5)=={"a","b"}
    assert paired_draw(42,0)==paired_draw(42,0)
    assert paired_draw(42,0)!=paired_draw(42,1)


def test_separate_activation_acknowledgement_and_observation():
    state=JointRuntime(EVENTS,frozenset({"a","b"}))
    assert state.observe((0,0),1) is None
    assert state.observe((1,0),2)=="0:0>1:0"
    assert state.pending=={"a"}
    state.acknowledge("a")
    assert not state.valid
    state.confirm_costmap("a")
    assert state.valid
    assert state.observe((2,0),3)=="1:0>2:0"
    assert state.pending=={"b"}
    state.acknowledge("b")
    state.confirm_costmap("b")
    assert state.valid
    with pytest.raises(ValueError):
        state.acknowledge("b")


def test_reverse_stale_and_gap_do_not_activate():
    state=JointRuntime(EVENTS,frozenset({"a","b"}))
    state.observe((1,0),10)
    state.observe((0,0),11)
    state.observe((1,0),11)
    state.observe((2,0),12)
    assert not state.activated
    assert state.stale_count==1 and len(state.gaps)==1
    assert not state.valid


def test_unrealized_event_not_applied():
    state=JointRuntime(EVENTS,frozenset())
    state.observe((0,0),1)
    state.observe((1,0),2)
    assert state.activated=={"a"} and not state.pending and state.valid
    with pytest.raises(ValueError):
        state.acknowledge("a")


@pytest.mark.parametrize("law",[
    ((frozenset(),.4),(frozenset({"a","b"}),.5)),
    ((frozenset(),.5),(frozenset({"a"}),.5)),
    ((frozenset(),.5),(frozenset({"c"}),.5)),
    ((frozenset(),.5),(frozenset(),.5)),
])
def test_invalid_laws(law):
    with pytest.raises(ValueError):
        validate_law(EVENTS,law)


def test_pilot_configuration_uses_same_cells_for_independent_and_correlated():
    path=Path(__file__).resolve().parents[1]/"config/sandbox_correlated_two_event_pilot.yaml"
    p=load_pilot(path)
    events,outcomes,safe=compile_model(p,-10,-10,.05,400,400)
    assert events[0].trigger==((163,189),(164,189))
    assert events[1].trigger==((174,189),(175,189))
    base={"planner_server":{"ros__parameters":{"GridBased":{"plugin":"old"}}}}
    result=inject_parameters(base,events,outcomes,safe,8.)
    assert "GridBased" in base["planner_server"]["ros__parameters"]
    params=result["planner_server"]["ros__parameters"]
    a,b=params["DynNavIndependent"],params["DynNavCorrelated"]
    assert a["history_hazards"]==b["history_hazards"]
    assert "history_joint_outcomes" not in a
    assert b["history_joint_outcomes"].startswith("none@0.5;")
