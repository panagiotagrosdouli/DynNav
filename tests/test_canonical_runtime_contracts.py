import math
from types import SimpleNamespace

import numpy as np
import pytest

from dynnav.core import GridMap, Pose, Trajectory
from dynnav.planning import DynamicRerouter, RiskAwareAStar
from dynnav.monitoring import RuntimeMonitor, SafeModeSupervisor
from dynnav.ros2 import Ros2Adapter
from dynnav.lab_grade import astar_plan, dijkstra_plan, SafetySupervisor, ReroutingSupervisor, FieldBundle
from dynnav.risk import cvar
from dynnav.evaluation.scientific_metrics import time_integral, executed_path_length
from dynnav.planners.grid_map import GridMap as DiscreteGrid
from dynnav.safety.supervisor import supervisor_state


def test_replan_after_map_change_even_with_low_cached_risk():
    grid = GridMap(np.zeros((3, 5)))
    start, goal = Pose(0, 1), Pose(4, 1)
    planner = RiskAwareAStar(risk_weight=0, returnability_weight=0)
    active, _ = planner.plan(grid, start, goal)
    grid.occupancy[1, 2] = 1
    updated, replanned = DynamicRerouter(planner).maybe_replan(grid, start, goal, active)
    assert replanned and updated.poses[-1] == goal
    assert all(grid.probability(p) < .98 for p in updated.poses)


def test_budget_does_not_report_discovered_goal_as_settled():
    grid = GridMap(np.zeros((1, 2)))
    trajectory, metrics = RiskAwareAStar(max_expansions=1).plan(grid, Pose(0, 0), Pose(1, 0))
    assert not metrics.path_found and math.isinf(trajectory.cost)


@pytest.mark.parametrize("planner", [astar_plan, dijkstra_plan])
def test_baselines_reject_blocked_start(planner):
    route, expansions = planner(GridMap(np.array([[1., 0.]])), Pose(0, 0), Pose(1, 0))
    assert math.isinf(route.cost) and expansions == 0


def test_invalid_trajectory_never_authorizes_motion():
    grid = GridMap(np.zeros((1, 2)))
    invalid = Trajectory((Pose(0, 0), Pose(1, 0)), 1., float("nan"), 1.)
    assert SafeModeSupervisor(RuntimeMonitor()).mode(grid, Pose(0, 0), invalid) == "stop"
    assert Ros2Adapter().command_from_trajectory(invalid).target is None
    valid = Trajectory(invalid.poses, 1., 0., 1.)
    assert Ros2Adapter().command_from_trajectory(valid, "stop").target is None
    assert SafetySupervisor().decide(float("nan"), 0., 1.).mode == "SAFE_STOP"
    assert supervisor_state(float("nan"), 0., 1.) == "STOP"


@pytest.mark.parametrize("raw", [[-2], [101], [float("nan")]])
def test_ros_map_rejects_bad_values(raw):
    message = SimpleNamespace(info=SimpleNamespace(width=1, height=1, resolution=1.), data=raw)
    with pytest.raises(ValueError):
        Ros2Adapter().occupancy_from_message(message)


def test_blocked_path_overrides_cooldown():
    fields = FieldBundle(np.zeros((1,2)),np.zeros((1,2)),np.ones((1,2)))
    route = Trajectory((Pose(0,0),Pose(1,0)),1.,.8,1.)
    supervisor = ReroutingSupervisor(cooldown_steps=5)
    assert supervisor.evaluate(1,route,fields,Pose(0,0),route.poses).should_reroute
    assert supervisor.evaluate(2,route,fields,Pose(0,0),route.poses,[Pose(1,0)]).should_reroute


def test_empirical_cvar_fractional_boundary():
    assert cvar(np.array([0., 0., 10.]), .5) == pytest.approx(10/1.5)
    assert cvar(np.array([0., 0., 10.]), .9) == pytest.approx(10.)


def test_metrics_and_grid_boundaries():
    assert time_integral([0.,1.,3.],[0.,2.,2.]) == pytest.approx(5.)
    with pytest.raises(ValueError):
        executed_path_length([(float("nan"),0.)])
    assert not DiscreteGrid.from_obstacles(2,2).passable((-1,0))
    with pytest.raises(ValueError):
        GridMap(np.array([[float("nan")]]))


def test_unchanged_free_route_is_retained():
    grid = GridMap(np.zeros((1, 4)))
    planner = RiskAwareAStar()
    start, goal = Pose(0, 0), Pose(3, 0)
    active, _ = planner.plan(grid, start, goal)
    updated, replanned = DynamicRerouter(planner).maybe_replan(grid, Pose(1, 0), goal, active)
    assert updated == active and not replanned
