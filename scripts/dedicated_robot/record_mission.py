"""Bounded foreground supervisor for isolated Gazebo mission + ROS bag recording."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import time

MCAP_MAGIC = b"\x89MCAP0\r\n"
COMMON_TOPICS = ("/clock", "/scan", "/odom", "/tf", "/tf_static", "/map", "/cmd_vel")


def stop_process(process, grace=15.0):
    """Stop the child's own process group; never wait indefinitely."""
    if process.poll() is not None:
        return {"returncode": process.returncode, "escalation": "already_exited"}
    for sig, timeout in ((signal.SIGINT, grace), (signal.SIGTERM, 5.), (signal.SIGKILL, 5.)):
        try:
            os.killpg(process.pid, sig)
        except ProcessLookupError:
            pass
        try:
            return {"returncode": process.wait(timeout=timeout), "escalation": sig.name}
        except subprocess.TimeoutExpired:
            continue
    return {"returncode": process.poll(), "escalation": "unreaped"}


def validate_bag(directory, required):
    """Check recorder-produced metadata and complete MCAP file framing."""
    import yaml

    info = yaml.safe_load((directory / "metadata.yaml").read_text())["rosbag2_bagfile_information"]
    if info["storage_identifier"] != "mcap":
        raise ValueError("unexpected storage format")
    counts = {row["topic_metadata"]["name"]: int(row["message_count"])
              for row in info["topics_with_message_count"]}
    if any(v < 0 for v in counts.values()) or sum(counts.values()) != int(info["message_count"]):
        raise ValueError("message count mismatch")
    if any(counts.get(topic, 0) <= 0 for topic in required):
        raise ValueError("missing required topic messages")
    paths = info["relative_file_paths"]
    if not paths or len(paths) != len(set(paths)):
        raise ValueError("missing or duplicate MCAP paths")
    hashes = {}
    for name in paths:
        path = (directory / name).resolve()
        if path.parent != directory.resolve() or path.suffix != ".mcap":
            raise ValueError("invalid bag file path")
        digest = hashlib.sha256()
        with path.open("rb") as f:
            if f.read(8) != MCAP_MAGIC:
                raise ValueError("invalid MCAP header")
            f.seek(-8, os.SEEK_END)
            if f.read(8) != MCAP_MAGIC:
                raise ValueError("unclosed MCAP footer")
            f.seek(0)
            for block in iter(lambda: f.read(1024 * 1024), b""):
                digest.update(block)
        hashes[name] = digest.hexdigest()
    return {"message_count": int(info["message_count"]), "topic_counts": counts,
            "mcap_sha256": hashes, "metadata_sha256": hashlib.sha256(
                (directory / "metadata.yaml").read_bytes()).hexdigest(),
            "scope": "metadata and file framing checks, not independent decoding of every message"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--path-topic", required=True, choices=("/plan", "/dynnav/research_path"))
    parser.add_argument("--timeout", type=float, default=300.)
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not command or not 0 < args.timeout <= 600:
        parser.error("bounded mission command required")
    if os.environ.get("ROS_DOMAIN_ID") != "76" or os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE") != "LOCALHOST":
        parser.error("isolated simulation only")
    args.out.mkdir(parents=True, exist_ok=True)
    bag = args.out / "bag"
    if bag.exists():
        parser.error("refusing to overwrite an existing bag")
    topics = [*COMMON_TOPICS, args.path_topic]
    report = {"scope": "isolated simulation evidence", "passed": False,
              "mission_returncode": None, "physical_robot_trials": 0}
    recorder = None
    mission = None
    try:
        # A foreground Python supervisor starts children with independent process
        # groups. A background shell command can inherit ignored SIGINT.
        with (args.out / "bag.log").open("w") as log:
            recorder = subprocess.Popen(
                ["ros2", "bag", "record", "-s", "mcap", "-o", str(bag), "--topics", *topics],
                stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                start_new_session=True,
            )
            deadline = time.monotonic() + 30.
            while time.monotonic() < deadline:
                if recorder.poll() is not None:
                    raise RuntimeError("recorder exited before mission")
                text = (args.out / "bag.log").read_text(errors="replace")
                if all(f"Subscribed to topic '{topic}'" in text for topic in COMMON_TOPICS):
                    break
                time.sleep(.1)
            else:
                raise RuntimeError("recorder common-topic discovery timeout")
            # Research path is created by the mission itself; it cannot be
            # required before spawning the mission. Require its recorded count afterward.
            mission = subprocess.Popen(command, stdin=subprocess.DEVNULL, start_new_session=True)
            try:
                report["mission_returncode"] = mission.wait(timeout=args.timeout)
            except subprocess.TimeoutExpired:
                report["mission_timeout"] = True
                report["mission_stop"] = stop_process(mission, grace=5.)
                report["mission_returncode"] = mission.returncode
    except (OSError, RuntimeError, KeyboardInterrupt) as exc:
        report["failure"] = f"{type(exc).__name__}: {exc}"
    finally:
        if mission is not None and mission.poll() is None:
            report["mission_stop"] = stop_process(mission, grace=5.)
        if recorder is not None:
            report["recorder_stop"] = stop_process(recorder)
        try:
            report["bag"] = validate_bag(bag, topics)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            report["bag_error"] = f"{type(exc).__name__}: {exc}"
        report["passed"] = (
            report["mission_returncode"] == 0
            and not report.get("mission_timeout")
            and "failure" not in report
            and report.get("recorder_stop", {}).get("escalation") == "SIGINT"
            and report["recorder_stop"]["returncode"] == 0
            and "bag" in report
        )
        (args.out / "recording.json").write_text(json.dumps(report, indent=2) + "\n")
        print(json.dumps(report, indent=2), flush=True)
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
