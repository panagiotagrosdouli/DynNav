"""Native ROS 2 entry point for C17 Cartographer; prepared bundle required."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "scripts/dedicated_robot"))
from local_launch import make_launch


def generate_launch_description():
    return make_launch("C17", HERE)
