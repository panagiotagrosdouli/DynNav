"""Start one dedicated contribution robot; simulation only, no automatic goals."""
import argparse
import fcntl
import json
import os
import signal
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
BRINGUP = ROOT / "ros2_ws/src/dynnav_bringup/scripts"
MISSION_IDS = frozenset([*(f"C{i:02d}" for i in range(1, 11)), "C11", "C12", "C13", "C14", "C15", "C16", "C17", "C18", "C19", "C20", "C21", "C22", "C23", "C24", "C25", "C26"])


def mission_command(robot_id, out, clearance, fixed_target=False, independent_consensus=False):
    if independent_consensus and robot_id != "C26":
        raise ValueError("independent consensus is C26 only")
    if fixed_target and robot_id != "C22":
        raise ValueError("fixed target is C22 only")
    py = sys.executable
    if robot_id == "C01":
        return [py, str(HERE / "record_mission.py"), "--out", str(out),
                "--path-topic", "/plan", "--", py, str(BRINGUP / "probe_navigation.py"),
                "--simulation-only", "--require-zero-costmap", "--base-frame", "base_footprint",
                "--clearance", str(clearance), "--out", str(out / "navigation.json"), "--timeout", "120"]
    if robot_id in {"C03", "C04", "C07"}:
        return [py, str(HERE / "record_mission.py"), "--out", str(out),
                "--path-topic", "/dynnav/research_path", "--", py,
                str(ROOT / "scripts/live_nav2/mission.py"), "--id", robot_id,
                "--platform", f"dedicated {robot_id} SDF", "--base-frame", "base_footprint",
                "--clearance", str(clearance),
                "--evaluation-truth", f"/model/{robot_id.lower()}/ground_truth",
                "--out", str(out / "mission")]
    scripts = {"C02": ("c02_live_intervals.py", "c02"),
               "C05": ("c05_live_diagnostics.py", "c05"),
               "C06": ("c06_live_resources.py", "c06"),
               "C08": ("c08_c10_scan_policies.py", "policy"),
               "C09": ("c09_live_pair.py", "c09"),
               "C10": ("c08_c10_scan_policies.py", "policy")}
    if robot_id in {"C21", "C22"}:
        from build import registry
        script = ROOT / registry(robot_id)[0]["directory"] / "robot/research.py"
        return [py, str(script), "--out", str(out / robot_id.lower()), "--clearance", str(clearance),
                "--bundle", str(out / "bundle")] + (["--strategy", "fixed_target"] if fixed_target else [])
    if robot_id == "C26" and independent_consensus:
        from build import registry
        script = ROOT / registry(robot_id)[0]["directory"] / "robot/independent_research.py"
        return [py, str(script), "--out", str(out / "c26_independent"), "--clearance", str(clearance)]
    if robot_id in {"C11", "C12", "C13", "C14", "C16", "C19", "C20", "C23", "C24", "C25", "C26"}:
        from build import registry
        script = ROOT / registry(robot_id)[0]["directory"] / "robot/research.py"
        return [py, str(script), "--out", str(out / robot_id.lower()),
                "--clearance", str(clearance)]
    if robot_id in {"C15", "C17", "C18"}:
        return [py, str(HERE / "c15_c17_c18_live.py"), "--id", robot_id,
                "--out", str(out / robot_id.lower()), "--clearance", str(clearance)]
    if robot_id not in scripts:
        raise ValueError(f"{robot_id}: no dedicated research mission is wired")
    script, dirname = scripts[robot_id]
    cmd = [py, str(HERE / script), "--out", str(out / dirname)]
    if robot_id in {"C02", "C09"}:
        cmd += ["--clearance", str(clearance)]
    if robot_id in {"C08", "C10"}:
        cmd += ["--id", robot_id]
    return cmd


def package_file(package, relative):
    prefix = subprocess.check_output(["ros2", "pkg", "prefix", package], text=True).strip()
    return Path(prefix) / "share" / package / relative


def stop_group(process):
    for sig, timeout in ((signal.SIGINT, 15), (signal.SIGTERM, 5), (signal.SIGKILL, 5)):
        try:
            os.killpg(process.pid, sig)
        except ProcessLookupError:
            break
        try:
            process.wait(timeout=timeout)
            break
        except subprocess.TimeoutExpired:
            continue
    process.wait()


def main(robot_id):
    parser = argparse.ArgumentParser(description=f"{robot_id} dedicated Gazebo/ROS 2/Nav2 simulation")
    parser.add_argument("--out", type=Path, help="new directory for generated files and logs")
    parser.add_argument("--scenario", action="store_true", help="use the contribution-specific static research scene")
    parser.add_argument("--headless", action="store_true", help="omit Gazebo GUI and RViz2")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--prepare-only", action="store_true", help="generate bundle without starting ROS")
    mode.add_argument("--check-only", action="store_true", help="check startup, then stop without motion")
    mode.add_argument("--mission", action="store_true", help="run existing scoped probe/mission and exit; C01-C26")
    parser.add_argument("--fixed-target", action="store_true", help="C22 mission fixed-target baseline")
    parser.add_argument("--independent-consensus", action="store_true", help="C26 independent-process passive diagnostic")
    args = parser.parse_args()
    if args.independent_consensus and (robot_id != "C26" or not args.mission):
        parser.error("--independent-consensus requires C26 --mission")
    if args.fixed_target and (robot_id != "C22" or not args.mission):
        parser.error("--fixed-target requires C22 --mission")
    if args.mission and args.scenario:
        parser.error("existing mission gates are frozen to the commissioning world; use readiness or manual simulation for research scenes")
    if args.mission and robot_id not in MISSION_IDS:
        parser.error("no dedicated contribution mission is wired; use normal launch for base-stack commissioning")
    if os.environ.get("ROS_DISTRO") != "jazzy":
        parser.error("source ROS 2 Jazzy and the built dynnav_nav2_cpp overlay first")

    # The existing launch/startup probes require domain 76. Do not share that
    # local ROS graph with another wrapper or any hardware/other ROS processes.
    os.environ.update(ROS_DOMAIN_ID="76", ROS_AUTOMATIC_DISCOVERY_RANGE="LOCALHOST",
                      RMW_IMPLEMENTATION="rmw_cyclonedds_cpp",
                      GZ_PARTITION=f"dynnav_{robot_id.lower()}_{uuid.uuid4().hex}")
    out = args.out.resolve() if args.out else Path(tempfile.mkdtemp(prefix=f"dynnav-{robot_id.lower()}-"))
    if args.out:
        out.mkdir(parents=True, exist_ok=False)
    print(f"{robot_id} evidence: {out}", flush=True)

    def interrupted(signum, frame):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, interrupted)
    children = []

    def start(cmd, log):
        with log.open("w") as stream:
            process = subprocess.Popen(cmd, cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT,
                                       start_new_session=True)
        children.append(process)
        return process

    def checked(cmd, log, timeout):
        proc = start(cmd, log)
        try:
            rc = proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            stop_group(proc)
            raise
        if rc:
            raise RuntimeError(f"exit {rc}; inspect {log}")

    lock_path = Path(tempfile.gettempdir()) / f"dynnav-local-domain-76-{os.getuid()}.lock"
    try:
        with lock_path.open("a") as lock:
            if not args.prepare_only:
                try:
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError as err:
                    raise RuntimeError("another local dedicated wrapper is running") from err
            checked([sys.executable, str(HERE / "build.py"), "--id", robot_id,
                     "--out", str(out / "bundle"),
                     "--nav2-params", str(package_file("nav2_bringup", "params/nav2_params.yaml")),
                     "--slam-params", str(package_file("slam_toolbox", "config/mapper_params_online_sync.yaml"))] + (["--scenario"] if args.scenario else [])
                    + (["--ppo-control"] if robot_id in {"C21", "C22"} and args.mission else []),
                    out / "build.log", 60)
            if args.prepare_only:
                return 0
            from build import registry
            local = ROOT / registry(robot_id)[0]["directory"] / "robot/simulation.launch.py"
            launch = start(["ros2", "launch", str(local),
                            f"bundle:={out / 'bundle'}", f"rviz:={not args.headless}"], out / "launch.log")
            try:
                checked([sys.executable, str(BRINGUP / "start_staged_simulation.py"),
                         "--simulation-only", "--out", str(out / "startup.json")], out / "startup.log", 600)
                if launch.poll() is not None:
                    raise RuntimeError("simulation launch exited")
                checked([sys.executable, str(BRINGUP / "probe_live_slam.py"),
                         "--timeout", "90", "--out", str(out / "readiness.json")], out / "readiness.log", 120)
                checked([sys.executable, str(HERE / "scan_audit.py"), "--expected-samples", "1080",
                         "--out", str(out / "scan_audit.json")], out / "scan_audit.log", 120)
                if launch.poll() is not None:
                    raise RuntimeError("simulation launch exited")
                if args.check_only:
                    return 0
                if not args.headless:
                    start(["gz", "sim", "-g"], out / "gazebo_gui.log")
                if args.mission:
                    clearance = json.loads((out / "bundle/manifest.json").read_text())["bounding_radius_m"]
                    checked(mission_command(robot_id, out, clearance, args.fixed_target, args.independent_consensus), out / "mission.log", 600)
                    if robot_id == "C01":
                        import re
                        traces = re.findall(r"^.*C01 planner=GridBased learned=1 .*neural_calls=[1-9][0-9]*.*$",
                                            (out / "launch.log").read_text(), re.MULTILINE)
                        if not traces:
                            raise RuntimeError("C01 native learned planner trace missing")
                        (out / "c01_planner_trace.log").write_text("\n".join(traces) + "\n")
                    return 0
                print("Base stack ready. No motion goal was sent. Ctrl-C to stop.", flush=True)
                return launch.wait() or 1
            finally:
                for process in reversed(children):
                    stop_group(process)
    except KeyboardInterrupt:
        return 130
    except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
        print(f"{robot_id}: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit("Use the individual contributions/<track>/robot/launch.py entry point.")
