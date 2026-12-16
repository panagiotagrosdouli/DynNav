"""Download exact reviewed GitHub artifacts and extract only evidence files."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import tempfile
import zipfile

ROOT=Path(__file__).resolve().parents[2]
REPO="panagiotagrosdouli/DynNav"
REQUIRED={"mission.mp4","preview.gif","video_metadata.json","windows.txt",
          "video_evidence.json","source_revision.txt"}
MAX_ARTIFACT=100*1024*1024


def extract(archive,directory):
    with zipfile.ZipFile(archive) as z:
        selected={}
        for item in z.infolist():
            if item.filename not in REQUIRED:continue
            if item.filename in selected or item.is_dir() or item.file_size>MAX_ARTIFACT:
                raise ValueError("ambiguous or oversized evidence member")
            selected[item.filename]=item
        if set(selected)!=REQUIRED or sum(i.file_size for i in selected.values())>MAX_ARTIFACT:
            raise ValueError("incomplete or oversized reviewed evidence")
        directory.mkdir(parents=True,exist_ok=False)
        for name,item in selected.items():
            (directory/name).write_bytes(z.read(item))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    manifest=json.loads((ROOT/"scripts/real_robot/reviewed_videos.json").read_text())
    seen=set()
    for row in manifest["artifacts"]:
        aid=row["artifact_id"];rid=row["run_id"];name=row["artifact_name"]
        if (type(aid) is not int or aid<=0 or type(rid) is not int or rid<=0
            or not re.fullmatch(r"(dedicated-C(?:0[1-9]|1[0-9]|2[0-6])|C27-theory-reference)",name)
            or name in seen):
            raise ValueError("invalid or duplicate reviewed artifact identity")
        seen.add(name)
        endpoint=f"repos/{REPO}/actions/artifacts/{aid}"
        m=json.loads(subprocess.check_output(["gh","api",endpoint],timeout=30))
        if (m["id"]!=aid or m["name"]!=name or m["workflow_run"]["id"]!=rid
            or m["expired"] or not 0<m["size_in_bytes"]<=MAX_ARTIFACT):
            raise ValueError("GitHub artifact identity/retention mismatch: "+name)
        with tempfile.TemporaryDirectory() as tmp:
            archive=Path(tmp)/"artifact.zip"
            with archive.open("wb") as stream:
                subprocess.run(["gh","api",endpoint+"/zip"],stdout=stream,check=True,timeout=120)
            if archive.stat().st_size>MAX_ARTIFACT:raise ValueError("oversized download")
            extract(archive,args.out/name)
        print(f"Retrieved exact artifact {aid}: {name}",flush=True)


if __name__=="__main__":
    main()
