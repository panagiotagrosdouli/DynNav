from core.advanced_planners import ObstacleRect, segment_free, prm_build_roadmap, dijkstra, RRTPlanner


def test_segment_intersects_thin_obstacle():
    obstacles = [ObstacleRect(0.49, 0, 0.51, 1)]
    assert not segment_free((0, 0.5), (1, 0.5), obstacles)
    assert segment_free((0, 0), (0, 1), obstacles)


def test_disconnected_roadmap():
    assert dijkstra([(0, 0), (1, 1)], {}, 0, 1) is None


def test_fully_blocked_sampling_terminates():
    assert prm_build_roadmap(2, 1, [ObstacleRect(0, 0, 1, 1)]) == ([], {})


def test_rrt_cannot_cross_wall():
    planner = RRTPlanner((0, 0.5), (1, 0.5), [ObstacleRect(0.49, 0, 0.51, 1)],
                         step_size=1, goal_sample_rate=1, max_iters=5)
    assert planner.plan() is None


def test_rrt_exact_goal():
    planner = RRTPlanner((0, 0), (0.1, 0), [], step_size=1, goal_sample_rate=1, max_iters=1)
    assert planner.plan() == [(0, 0), (0.1, 0)]
