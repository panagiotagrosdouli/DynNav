import importlib.util
import sys
from pathlib import Path

import pytest

pytest.importorskip('torch')
path = Path(__file__).resolve().parents[1] / 'curriculum_rl.py'
spec = importlib.util.spec_from_file_location('c22_actual_training', path)
module = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = module
spec.loader.exec_module(module)


def test_curriculum_uses_actual_ppo_updates_and_records_episode_stage(tmp_path):
    log = module.run_curriculum_training(n_episodes=2, out_csv=str(tmp_path / 'training.csv'), seed=25)
    assert len(log) == 2
    assert all(row['policy_update_l2'] > 0 for row in log)
    assert all('value_loss' in row and 'policy_loss' in row for row in log)
    assert all(row['stage'] == 'easy' for row in log)
    repeated = module.run_curriculum_training(n_episodes=2, out_csv=str(tmp_path / 'repeat.csv'), seed=25)
    assert log == repeated


def test_reverse_strategy_keeps_the_final_world_and_moves_the_goal_away():
    scheduler = module.CurriculumScheduler(strategy=module.CurriculumStrategy.REVERSE, window_size=3)
    final = module.CURRICULUM_STAGES[-1]
    distances = []
    for _ in range(len(module.CURRICULUM_STAGES)):
        stage = scheduler.current
        assert (stage.n_obstacles, stage.map_size, stage.obstacle_speed) == (
            final.n_obstacles, final.map_size, final.obstacle_speed)
        distances.append(stage.goal_dist_range)
        for _ in range(3):
            scheduler.record_episode(False)
        assert scheduler.current is stage
        for _ in range(3):
            scheduler.record_episode(True)
    assert distances == [stage.goal_dist_range for stage in module.CURRICULUM_STAGES]
    assert module.CURRICULUM_STAGES[0].n_obstacles == 2
