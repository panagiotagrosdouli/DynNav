"""C22 Mentor: fixed-stage goal-distance curriculum versus fixed target PPO."""
import importlib.util
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from curriculum_rl import CurriculumScheduler, CurriculumStrategy, DifficultyLevel

PILOT = HERE.parents[1] / "21_ppo_navigation_agent" / "robot/research.py"
spec = importlib.util.spec_from_file_location("dedicated_ppo_pilot", PILOT)
pilot = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pilot)


def make_scheduler(strategy):
    if strategy == "curriculum":
        distances = (.18, .36, .54)
    elif strategy == "fixed_target":
        distances = (.54,)
    else:
        raise ValueError("unknown curriculum arm")
    levels = [DifficultyLevel(f"goal_{d:.2f}m", 0, 6., 0., 0., (d, d)) for d in distances]
    # Only goal distance is applied to the actual static commissioning scene.
    return CurriculumScheduler(levels, CurriculumStrategy.FIXED, advance_every=1, window_size=1)


if __name__ == "__main__":
    raise SystemExit(pilot.main("C22", make_scheduler))
