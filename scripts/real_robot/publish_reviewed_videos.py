"""Stage only reviewed artifacts; no code from the downloaded archives is run."""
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
    seen=set()
    for row in reviewed["artifacts"]:
        rid=row["id"]
        if rid in seen:
            raise ValueError("duplicate contribution")
        seen.add(rid)
        directory=args.artifacts/row["artifact_name"]
        report=json.loads((directory/"video_evidence.json").read_text())
        if (report["contribution"]!=rid or report["run_id"]!=str(row["run_id"])
                or report["source_revision"]!=row["source_revision"]
                or report["scope"]!=row["scope"] or report["arm"]!="default"
                or report["experiment_exit_code"]!=row["exit_code"]
                or report["duration_seconds"]!=row["duration_seconds"]
                or report["sha256"]!=row["sha256"]):
            raise ValueError("reviewed manifest mismatch: "+rid)
        url=f"https://github.com/panagiotagrosdouli/DynNav/actions/runs/{row['run_id']}/artifacts/{row['artifact_id']}"
        print(publish(directory,url,ROOT))


if __name__=="__main__":
    main()
