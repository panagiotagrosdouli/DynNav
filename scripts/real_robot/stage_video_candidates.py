"""Prepare new recordings for review: verified previews, still frames and manifest rows.

Nothing is published here. A person or agent looks at the frames first, then the
rows and previews go to main through a pull request.
"""
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/dedicated_robot"))
from video_evidence import FILES, digest  # noqa: E402


def candidate(folder, listed, run_id):
    """Check one downloaded recording and return its manifest row, or None for a second arm."""
    report = json.loads((folder / "video_evidence.json").read_text())
    if report["arm"] != "default":
        return None
    if report["run_id"] != str(run_id) or report["physical_robot_trials"] != 0:
        raise ValueError(f"wrong run or scope: {folder.name}")
    for name in FILES:
        if digest(folder / name) != report["sha256"][name]:
            raise ValueError(f"hash mismatch: {folder.name}/{name}")
    return {"id": report["contribution"], "artifact_id": listed[folder.name], "exit_code": report["experiment_exit_code"],
            "duration_seconds": report["duration_seconds"], "sha256": report["sha256"], "run_id": int(run_id),
            "source_revision": report["source_revision"], "artifact_name": folder.name, "scope": report["scope"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifacts", type=Path, required=True, help="one folder per downloaded artifact")
    parser.add_argument("--listing", type=Path, required=True, help="GitHub's artifact listing for the run")
    parser.add_argument("--run-id", type=int, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    listed = {a["name"]: a["id"] for a in json.loads(args.listing.read_text())["artifacts"]}
    args.out.mkdir(parents=True)
    rows, missing = [], []
    for folder in sorted(p for p in args.artifacts.iterdir() if p.is_dir()):
        if not (folder / "video_evidence.json").is_file():
            missing.append(folder.name)
            continue
        row = candidate(folder, listed, args.run_id)
        if row is None:
            continue
        rows.append(row)
        shutil.copyfile(folder / "preview.gif", args.out / f"{row['id']}.gif")
        shutil.copyfile(folder / "video_evidence.json", args.out / f"{row['id']}.json")
        rate = 6 / row["duration_seconds"]
        subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(folder / "mission.mp4"), "-vf",
                        f"fps={rate:.5f},scale=640:-1,tile=3x2", "-frames:v", "1", str(args.out / f"{row['id']}.jpg")], check=True)
    (args.out / "candidates.json").write_text(json.dumps({"artifacts": rows, "without_video": missing}, indent=2) + "\n")
    print(len(rows), "candidates; without video:", missing)


if __name__ == "__main__":
    main()
