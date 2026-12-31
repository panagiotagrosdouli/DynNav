"""Compare each robot's wheel odometry with its true motion in Gazebo.

Every robot turns on the spot, both ways, and then drives straight, alone on a
flat floor. No sensors, ROS or navigation are involved, so any difference comes
from the wheels: their contact with the floor against the track and radius the
drive controller assumes.
"""
import argparse
import json
import math
import os
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/research_fleet"))
from fleet_common import registry, world  # noqa: E402

# Keep other simulators on this machine out of the measurement.
os.environ.setdefault("GZ_PARTITION", f"odometry_check_{os.getpid()}")

MOVES = (("turn_left", 0.0, 0.6, 6.0), ("turn_right", 0.0, -0.6, 6.0), ("straight", 0.2, 0.0, 5.0))


# C27 has a model but no mission, so it is not in the fleet registry.
EXTRA = {"C27": {"id": "C27", "namespace": "c27", "directory": "contributions/27_Recoverability_Theory"}}


def robots(ids):
    wanted = [item.strip().upper() for item in ids.split(",") if item.strip()]
    fleet = {r["id"]: r for r in registry(",".join(i for i in wanted if i not in EXTRA) or "C01")}
    return [EXTRA.get(i) or fleet[i] for i in wanted]


def bare_world(robot):
    """The fleet world with this robot only: no sensors and nothing to hit."""
    root = ET.fromstring(world([robot]))
    scene = root.find("world")
    for model in list(scene.findall("model")):
        if model.get("name", "").startswith("marker_"):
            scene.remove(model)
    for link in scene.iter("link"):
        for sensor in link.findall("sensor"):
            link.remove(sensor)
    return ET.tostring(root, encoding="unicode")


def read_track(path):
    """Return [x, y, unwrapped yaw] for each odometry message in the file."""
    track, previous, turns = [], None, 0.0
    for line in path.read_text().splitlines():
        try:
            pose = json.loads(line)["pose"]
        except (ValueError, KeyError):
            continue  # a line cut off when the recorder stopped
        p, q = pose.get("position", {}), pose.get("orientation", {})
        x, y, z, w = (float(q.get(k, 0)) for k in "xyzw")
        yaw = math.atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z))
        if previous is not None and abs(yaw - previous) > math.pi:
            turns -= math.copysign(2 * math.pi, yaw - previous)
        previous = yaw
        track.append((float(p.get("x", 0)), float(p.get("y", 0)), yaw + turns))
    return track


def change(before, after):
    return math.hypot(after[0] - before[0], after[1] - before[1]), after[2] - before[2]


def measure(robot):
    name = robot["namespace"]
    result = {"id": robot["id"], "moves": {}}
    with tempfile.TemporaryDirectory() as folder:
        folder = Path(folder)
        (folder / "world.sdf").write_text(bare_world(robot))
        files = {k: folder / f"{k}.jsonl" for k in ("odometry", "ground_truth")}
        processes = [subprocess.Popen(["gz", "sim", "-s", "-r", str(folder / "world.sdf")],
                                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)]
        streams = []
        try:
            for topic, path in files.items():
                streams.append(path.open("w"))
                processes.append(subprocess.Popen(
                    ["gz", "topic", "-e", "--json-output", "-t", f"/model/{name}/{topic}"],
                    stdout=streams[-1], stderr=subprocess.DEVNULL))

            def latest():
                return {k: read_track(p) for k, p in files.items()}

            deadline = time.monotonic() + 60
            while min(len(t) for t in latest().values()) < 20:
                if time.monotonic() > deadline:
                    raise RuntimeError(f"{robot['id']}: no odometry from Gazebo")
                time.sleep(0.5)

            def command(v, w):
                subprocess.run(["gz", "topic", "-t", f"/model/{name}/cmd_vel", "-m", "gz.msgs.Twist",
                                "-p", f"linear: {{x: {v}}}, angular: {{z: {w}}}"], check=True)

            for move, v, w, seconds in MOVES:
                before = {k: t[-1] for k, t in latest().items()}
                command(v, w)
                time.sleep(seconds)
                command(0, 0)
                time.sleep(2)  # at rest, so the two topics need no time matching
                after = {k: t[-1] for k, t in latest().items()}
                odom, true = (change(before[k], after[k]) for k in files)
                index = 0 if move == "straight" else 1
                if abs(true[index]) < 0.5:
                    raise RuntimeError(f"{robot['id']}: {move} moved only {true[index]:.3f}")
                result["moves"][move] = {
                    "odometry": round(odom[index], 4), "true": round(true[index], 4),
                    "error_percent": round(100 * (odom[index] / true[index] - 1), 2)}
        finally:
            for process in reversed(processes):
                process.terminate()
            for process in processes:
                try:
                    process.wait(10)
                except subprocess.TimeoutExpired:
                    process.kill()
            for stream in streams:
                stream.close()
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--ids", default=",".join(f"C{i:02d}" for i in range(1, 28)))
    parser.add_argument("--max-error-percent", type=float, default=1.0)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args(argv)
    rows = []
    for robot in robots(args.ids):
        rows.append(measure(robot))
        print(robot["id"], " ".join(f"{k} {m['error_percent']:+.2f}%" for k, m in rows[-1]["moves"].items()), flush=True)
    failed = [r["id"] for r in rows if any(abs(m["error_percent"]) > args.max_error_percent for m in r["moves"].values())]
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps({"max_error_percent": args.max_error_percent, "robots": rows, "failed": failed}, indent=2) + "\n")
    if failed:
        raise SystemExit("odometry differs from the true motion: " + ", ".join(failed))


if __name__ == "__main__":
    main()
