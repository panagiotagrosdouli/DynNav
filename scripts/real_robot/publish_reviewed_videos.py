"""Stage only explicitly reviewed immutable-run artifacts into the relevant READMEs."""
import argparse
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"scripts/dedicated_robot"))
from video_evidence import publish


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifacts",required=True,type=Path)
    args=parser.parse_args()
    reviewed=json.loads((ROOT/"scripts/real_robot/reviewed_videos.json").read_text())
    for row in reviewed["artifacts"]:
        directory=args.artifacts/("dedicated-"+row["id"])
        report=json.loads((directory/"video_evidence.json").read_text())
        if (report["contribution"]!=row["id"] or report["run_id"]!=str(reviewed["run_id"])
                or report["source_revision"]!=reviewed["source_revision"]
                or report["experiment_exit_code"]!=row["exit_code"]
                or report["duration_seconds"]!=row["duration_seconds"]
                or report["sha256"]!=row["sha256"]):
            raise ValueError("reviewed manifest mismatch: "+row["id"])
        url=f"https://github.com/panagiotagrosdouli/DynNav/actions/runs/{reviewed['run_id']}/artifacts/{row['artifact_id']}"
        print(publish(directory,url,ROOT))


if __name__=="__main__":
    main()
