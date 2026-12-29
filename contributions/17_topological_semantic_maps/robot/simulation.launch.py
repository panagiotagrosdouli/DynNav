"""Native ROS 2 entry point for C17 Cartographer; prepared bundle required."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "scripts/dedicated_robot"))
from local_launch import make_launch


def generate_launch_description():
    return make_launch("C17", HERE)
