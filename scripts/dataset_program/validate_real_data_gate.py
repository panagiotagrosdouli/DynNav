"""Validate all 28 real-data evidence contracts, not scientific adequacy."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]


def main():
    config=json.loads((ROOT/"configs/contributions/real_data_gate.json").read_text())
    tracks=config["tracks"]
    if [t["id"] for t in tracks]!=[f"C{i:02}" for i in range(28)]:
        raise ValueError("missing/duplicate tracks")
    rows=[]
    for t in tracks:
        if (not t["official_source"].startswith("https://")
                or not t["remaining_gate"] or not t["evidence_class"]
                or t["full_real_world_validation"] is not False
                or t["physical_dynnav_trials"]!=0):
            raise ValueError("invalid evidence boundary "+t["id"])
        path=ROOT/t["retained_report"]
        data=path.read_bytes()
        json.loads(data)
        if not (ROOT/t["workflow"]).is_file():
            raise ValueError("missing workflow")
        rows.append(dict(id=t["id"],report=t["retained_report"],sha256=hashlib.sha256(data).hexdigest(),
                         evidence_class=t["evidence_class"],remaining_gate=t["remaining_gate"]))
    for job in config["new_executions"]:
        if job["status"]!="pending" or not (ROOT/job["script"]).is_file():
            raise ValueError("pending run contract mismatch")
    out=ROOT/"results/real_data_gate"
    out.mkdir(parents=True,exist_ok=True)
    (out/"inventory.json").write_text(json.dumps(dict(contract_count=len(rows),tracks=rows,
        scope="path and hash inventory, not raw acquisition or full validation"),indent=2)+"\n")
    print("28 real-data contracts checked; no full validation claim")


if __name__=="__main__":
    main()
