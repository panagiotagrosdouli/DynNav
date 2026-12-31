"""Turn a building with doors into a Gazebo world, a map and Nav2 parameters.

The robot is C04 Odysseus with its own lidar and wheel odometry, taken from
scripts/dedicated_robot/build.py. Open doors wait above the building; shutting
one lowers a solid panel into the doorway, where the lidar sees it.
"""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ElementTree
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
THICK, HEIGHT, RESOLUTION, PARKED = 0.1, 0.8, 0.05, 6.0


def segments(scene: dict) -> list[tuple[float, float, float, float]]:
    """Walls with the doorways cut out. Walls and doors must be axis-aligned."""
    x0, y0, x1, y1 = scene["bounds"]
    solid = [(x0, y0, x1, y0), (x0, y1, x1, y1), (x0, y0, x0, y1), (x1, y0, x1, y1)]
    for ax, ay, bx, by in scene["walls"]:
        vertical = ax == bx
        if not vertical and ay != by:
            raise ValueError("walls must be horizontal or vertical")
        line, low, high = (ax, min(ay, by), max(ay, by)) if vertical else (ay, min(ax, bx), max(ax, bx))
        gaps = []
        for door in scene["doors"].values():
            (fx, fy), (tx, ty) = door["from"], door["to"]
            if (fx == tx == line) if vertical else (fy == ty == line):
                gaps.append(tuple(sorted((fy, ty) if vertical else (fx, tx))))
        for start, end in sorted(gaps):
            solid.append((line, low, line, start) if vertical else (low, line, start, line))
            low = end
        solid.append((line, low, line, high) if vertical else (low, line, high, line))
    return [s for s in solid if math.dist(s[:2], s[2:]) > 1e-6]


def box(name: str, segment, z: float, static: bool, colour: str) -> str:
    ax, ay, bx, by = segment
    size = f"{abs(bx - ax) + THICK} {abs(by - ay) + THICK} {HEIGHT}"
    if not static:  # a little play, so that a panel never touches the walls
        size = f"{max(abs(bx - ax) - 0.02, THICK)} {max(abs(by - ay) - 0.02, THICK)} {HEIGHT}"
    body = (
        "<gravity>false</gravity><inertial><mass>1000000</mass><inertia><ixx>200000</ixx><iyy>200000</iyy>"
        "<izz>200000</izz></inertia></inertial>"
    )
    shape = f"<geometry><box><size>{size}</size></box></geometry>"
    return (
        f'<model name="{name}"><static>{str(static).lower()}</static><pose>{(ax + bx) / 2} {(ay + by) / 2} {z} 0 0 0</pose>'
        f'<link name="link">{"" if static else body}<collision name="c">{shape}</collision><visual name="v">{shape}'
        f"<material><ambient>{colour}</ambient><diffuse>{colour}</diffuse></material></visual></link></model>"
    )


def draw_map(scene: dict, out: Path) -> None:
    x0, y0, x1, y1 = scene["bounds"]
    margin = 0.5
    origin = (x0 - margin, y0 - margin)
    width = round((x1 - x0 + 2 * margin) / RESOLUTION)
    height = round((y1 - y0 + 2 * margin) / RESOLUTION)
    pixels = bytearray(b"\xfe" * (width * height))
    for row in range(height):
        for column in range(width):
            x, y = origin[0] + (column + 0.5) * RESOLUTION, origin[1] + (row + 0.5) * RESOLUTION
            for ax, ay, bx, by in segments(scene):
                if (min(ax, bx) - THICK / 2 <= x <= max(ax, bx) + THICK / 2) and (
                    min(ay, by) - THICK / 2 <= y <= max(ay, by) + THICK / 2
                ):
                    pixels[(height - 1 - row) * width + column] = 0
    (out / "map.pgm").write_bytes(f"P5\n{width} {height}\n255\n".encode() + bytes(pixels))
    (out / "map.yaml").write_text(
        yaml.safe_dump(
            {
                "image": "map.pgm",
                "mode": "trinary",
                "resolution": RESOLUTION,
                "origin": [*origin, 0.0],
                "negate": 0,
                "occupied_thresh": 0.65,
                "free_thresh": 0.25,
            }
        )
    )


def planner_parameters(scene: dict, mode: str) -> dict:
    planner = {
        "plugin": "dynnav_nav2_cpp::DoorAwarePlanner",
        "mode": mode,
        "reliability_weight_m": float(scene["reliability_weight_m"]),
        "risk_weight": 5.0,
        "allow_unknown": False,
        "safe_point": [float(v) for v in scene["safe_point"]],
        "doors": list(scene["doors"]),
    }
    for name, door in scene["doors"].items():
        planner[name] = {
            "from": [float(v) for v in door["from"]],
            "to": [float(v) for v in door["to"]],
            "closes": door["closes"],
            "probability": float(door["probability"]),
        }
    return planner


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scene", type=Path, default=Path(__file__).with_name("depot.yaml"))
    parser.add_argument("--mode", choices=("history", "memoryless", "shortest", "navfn"), default="history")
    parser.add_argument("--nav2-params", type=Path, required=True)
    parser.add_argument("--slam-params", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    scene = yaml.safe_load(args.scene.read_text())
    args.out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as folder:
        bundle = Path(folder) / "bundle"
        command = [sys.executable, str(ROOT / "scripts/dedicated_robot/build.py"), "--id", "C04", "--out", str(bundle)]
        command += ["--nav2-params", str(args.nav2_params), "--slam-params", str(args.slam_params)]
        subprocess.run(command, check=True, stdout=subprocess.DEVNULL)
        world = (bundle / "world.sdf").read_text()
        for name in ("robot.urdf", "bridge.yaml"):
            (args.out / name).write_bytes((bundle / name).read_bytes())
        parameters = yaml.safe_load((bundle / "nav2.yaml").read_text())

    tree = ElementTree.fromstring(world)
    arena = tree.find("world")
    for model in arena.findall("model"):  # the borrowed world has its own test walls
        if model.get("name") not in ("floor", "c04"):
            arena.remove(model)
    if arena.find("model[@name='c04']") is None:
        raise RuntimeError("the robot model is missing from the generated world")

    extra = [box(f"wall{i}", s, HEIGHT / 2, True, "0.75 0.75 0.72 1") for i, s in enumerate(segments(scene))]
    for name, door in scene["doors"].items():
        extra.append(box(f"door_{name}", (*door["from"], *door["to"]), PARKED, False, "0.75 0.25 0.15 1"))
    arena.extend(ElementTree.fromstring(model) for model in extra)
    ElementTree.ElementTree(tree).write(args.out / "world.sdf", encoding="unicode")
    draw_map(scene, args.out)

    if args.mode != "navfn":  # otherwise keep Nav2's default planner as it came
        parameters["planner_server"]["ros__parameters"].update(
            {"planner_plugins": ["GridBased"], "GridBased": planner_parameters(scene, args.mode)}
        )
    # Nav2 waits only 20 ms for its own servers by default and then drops the trip; a busy computer needs longer.
    parameters["bt_navigator"]["ros__parameters"]["default_server_timeout"] = 1000
    x, y = scene["safe_point"]
    parameters["amcl"]["ros__parameters"].update(
        {"set_initial_pose": True, "initial_pose": {"x": float(x), "y": float(y), "z": 0.0, "yaw": 0.0}}
    )
    parameters["map_server"] = {"ros__parameters": {"yaml_filename": str((args.out / "map.yaml").resolve())}}
    for node in parameters.values():
        node.setdefault("ros__parameters", {})["use_sim_time"] = True if "ros__parameters" in node else None
    for name in ("global_costmap", "local_costmap"):
        parameters[name].pop("ros__parameters", None)
        parameters[name][name]["ros__parameters"]["use_sim_time"] = True
    (args.out / "nav2.yaml").write_text(yaml.safe_dump(parameters, sort_keys=False))
    (args.out / "scene.json").write_text(json.dumps({**scene, "mode": args.mode}, indent=1) + "\n")


if __name__ == "__main__":
    main()
