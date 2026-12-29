"""Generate C17 Cartographer's Gazebo / URDF / Nav2 / SLAM bundle locally."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "scripts/dedicated_robot"))
from prepare_robot import main

if __name__ == "__main__":
    raise SystemExit(main("C17", HERE))
