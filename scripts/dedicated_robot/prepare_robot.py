"""Prepare generated simulation files inside an individual contribution."""
import argparse
import os
from pathlib import Path

from build import main as build
from run_robot import package_file


def main(robot_id, robot_dir):
    p=argparse.ArgumentParser(description=f"{robot_id} local simulation bundle")
    p.add_argument("--commissioning",action="store_true",help="use the original commissioning world")
    p.add_argument("--out",type=Path,help="new output directory")
    args=p.parse_args()
    if os.environ.get("ROS_DISTRO")!="jazzy":
        p.error("source ROS 2 Jazzy first")
    variant="commissioning" if args.commissioning else "research"
    out=(args.out or robot_dir/"generated"/variant).resolve()
    flags=[] if args.commissioning else ["--scenario"]
    build(["--id",robot_id,"--out",str(out),"--nav2-params",
           str(package_file("nav2_bringup","params/nav2_params.yaml")),"--slam-params",
           str(package_file("slam_toolbox","config/mapper_params_online_sync.yaml")),*flags])
    print(f"{robot_id}: prepared {out}; no simulator started")
    return 0
