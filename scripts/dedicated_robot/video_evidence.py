"""Record and publish original simulator video evidence, never generated renders."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parents[2]
START = "<!-- dynnav-research-video:start -->"
END = "<!-- dynnav-research-video:end -->"
RUN_PATTERN = r"https://github\.com/panagiotagrosdouli/DynNav/actions/runs/([0-9]+)/artifacts/([0-9]+)"
SCOPES = {"scoped_experiment", "base_readiness_only", "individual_scene_readiness_only", "theory_reference"}
FILES = ("mission.mp4", "preview.gif", "video_metadata.json", "windows.txt")


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def record(out, rid, arm, scope, exit_code):
    if (not re.fullmatch(r"C(?:0[1-9]|1[0-9]|2[0-7])", rid) or scope not in SCOPES
            or (rid == "C27") != (scope == "theory_reference")):
        raise ValueError("invalid contribution or scope")
    if arm not in {"default", "fixed_target"} or (arm == "fixed_target" and rid != "C22"):
        raise ValueError("invalid experiment arm")
    revision = (out / "source_revision.txt").read_text().strip()
    run_id = os.environ.get("GITHUB_RUN_ID", "")
    if not re.fullmatch(r"[a-f0-9]{40}", revision) or not run_id.isdigit():
        raise ValueError("missing CI provenance")
    meta = json.loads((out / "video_metadata.json").read_text())
    duration = float(meta["format"]["duration"])
    if not 1 <= duration <= 910 or not any(s.get("codec_type") == "video" for s in meta["streams"]):
        raise ValueError("no valid video stream")
    report = {
        "schema_version": 1, "contribution": rid, "arm": arm, "scope": scope,
        "source_revision": revision, "run_id": run_id, "experiment_exit_code": exit_code,
        "duration_seconds": duration, "capture": "original Gazebo and RViz X11 screen recording",
        "physical_robot_trials": 0, "sha256": {name: digest(out / name) for name in FILES},
    }
    (out / "video_evidence.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def publish(artifact, url, root=ROOT):
    match = re.fullmatch(RUN_PATTERN, url)
    if not match:
        raise ValueError("provide exact GitHub run artifact URL")
    report = json.loads((artifact / "video_evidence.json").read_text())
    if report["schema_version"] != 1 or report["run_id"] != match[1]:
        raise ValueError("run identity mismatch")
    if report["capture"] != "original Gazebo and RViz X11 screen recording":
        raise ValueError("wrong capture type")
    if report["physical_robot_trials"] != 0 or report["scope"] not in SCOPES:
        raise ValueError("invalid scope")
    if report["arm"] != "default":
        raise ValueError("primary README requires default arm")
    if not re.fullmatch(r"[a-f0-9]{40}", report["source_revision"]):
        raise ValueError("invalid revision")
    if (artifact / "source_revision.txt").read_text().strip() != report["source_revision"]:
        raise ValueError("source mismatch")
    if not isinstance(report["experiment_exit_code"], int) or set(report["sha256"]) != set(FILES):
        raise ValueError("incomplete manifest")
    for name in FILES:
        if digest(artifact / name) != report["sha256"][name]:
            raise ValueError(f"hash mismatch: {name}")
    with (artifact / "preview.gif").open("rb") as stream:
        if stream.read(6) not in {b"GIF87a", b"GIF89a"}:
            raise ValueError("not a GIF")
    robots = json.loads((root / "configs/contributions/robot_fleet.json").read_text())["robots"]
    robot = next((r for r in robots if r["id"] == report["contribution"]), None)
    if report["contribution"] == "C27" and report["scope"] == "theory_reference":
        directory = root / "contributions/27_Recoverability_Theory"
        relative = "reference"
    elif robot is not None and report["scope"] != "theory_reference":
        directory = root / robot["directory"]
        relative = "robot"
    else:
        raise ValueError("no registered robot or explicit C27 reference")
    readme = directory / "README.md"
    old = readme.read_text()
    if old.count(START) != 1 or old.count(END) != 1 or old.index(START) > old.index(END):
        raise ValueError("README marker missing or ambiguous")
    scope = report["scope"].replace("_", " ")
    result = "exit 0 (execution only)" if report["experiment_exit_code"] == 0 else f'failed (exit {report["experiment_exit_code"]})'
    body = (
        f"{START}\n### Dedicated ROS 2 / Gazebo recording\n\n"
        f"![{report['contribution']} original simulation excerpt]({relative}/research_video.gif)\n\n"
        f"[Full MP4, metadata and experiment artifact]({url}) · "
        f"[Video provenance]({relative}/research_video.json)\n\n"
        f"Scope: {scope}; {result}. Original simulation footage, not a physical robot or proof of efficacy.\n"
        f"{END}"
    )
    target = directory / relative
    shutil.copyfile(artifact / "preview.gif", target / "research_video.gif")
    report["artifact_url"] = url
    (target / "research_video.json").write_text(json.dumps(report, indent=2) + "\n")
    readme.write_text(old[:old.index(START)] + body + old[old.index(END) + len(END):])
    return readme


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    capture = sub.add_parser("record")
    capture.add_argument("--out", type=Path, required=True)
    capture.add_argument("--id", required=True)
    capture.add_argument("--arm", required=True)
    capture.add_argument("--scope", required=True)
    capture.add_argument("--exit-code", type=int, required=True)
    publication = sub.add_parser("publish")
    publication.add_argument("--artifact", type=Path, required=True)
    publication.add_argument("--artifact-url", required=True)
    args = parser.parse_args()
    if args.command == "record":
        record(args.out, args.id, args.arm, args.scope, args.exit_code)
    else:
        print(publish(args.artifact, args.artifact_url))


if __name__ == "__main__":
    main()
