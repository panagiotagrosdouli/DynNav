"""Check each contribution's historical dataset and physical calibration evidence."""
import argparse
import hashlib
import json
from pathlib import Path
import re
from datetime import date

ROOT=Path(__file__).resolve().parents[2]


def read(path):
    return json.loads(Path(path).read_text())


def blob(path):
    raw=Path(path).read_bytes()
    return hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()


def verify_calibration(path,rid,required):
    path=Path(path).resolve()
    data=read(path)
    if data["id"]!=rid:
        raise ValueError("wrong robot")
    for k in ("physical_robot_id","operator","measurement_date"):
        if not isinstance(data[k],str) or not data[k].strip():
            raise ValueError("missing calibration identity")
    date.fromisoformat(data["measurement_date"])
    rows=data["measurements"]
    if sorted(r["role"] for r in rows)!=sorted(required):
        raise ValueError("required measured roles missing or duplicate")
    checked=[]
    for row in rows:
        for k in ("measurement","method","units","uncertainty"):
            if not isinstance(row[k],str) or not row[k].strip():
                raise ValueError("missing measurement metadata")
        if not row["artifacts"]:
            raise ValueError("missing original measured artifacts")
        for a in row["artifacts"]:
            rel=Path(a["path"])
            p=(path.parent/rel).resolve()
            if rel.is_absolute() or not p.is_relative_to(path.parent) or not p.is_file() or not p.stat().st_size:
                raise ValueError("missing/invalid calibration artifact")
            sha=hashlib.sha256(p.read_bytes()).hexdigest()
            if sha!=a["sha256"]:
                raise ValueError("calibration checksum mismatch")
            checked.append({"role":row["role"],"sha256":sha})
    return {"status":"ARTIFACT_INTEGRITY_CHECKED_EXPERT_REVIEW_REQUIRED",
            "physical_robot_id":data["physical_robot_id"],"artifacts":checked}


def validate(rid,robot_dir,calibration_manifest=None):
    robot=next(r for r in read(ROOT/"configs/contributions/robot_fleet.json")["robots"] if r["id"]==rid)
    if robot_dir.resolve()!=(ROOT/robot["directory"]/"robot").resolve():
        raise ValueError("wrong contribution directory")
    ds,cal=read(robot_dir/"dataset.json"),read(robot_dir/"calibration.json")
    g=next(t for t in read(ROOT/"configs/contributions/real_data_gate.json")["tracks"] if t["id"]==rid)
    a=next(t for t in read(ROOT/"docs/audits/REAL_DATA_REPLAY_2026-12-15.json")["tracks"] if t["id"]==rid)
    if any(x["id"]!=rid or x["robot"]!=robot["name"] for x in (ds,cal)):
        raise ValueError("identity mismatch")
    if (ds["dataset"]!=g["dataset"] or ds["official_source"]!=g["official_source"]
            or ds["remaining_gate"]!=g["remaining_gate"] or ds["evidence_class"]!=g["evidence_class"]
            or ds["replay_workflow"]!=g["workflow"] or ds["full_real_world_validation"] is not False
            or ds["physical_dynnav_trials"]!=0 or ds["raw_data_committed"] is not False):
        raise ValueError("evidence boundary mismatch")
    h=ds["observed_run"]
    if (h["id"]!=a["run_id"] or h["scope"]!=a["scope"] or h["status"]!="completed"
            or h["conclusion"]!="success" or h["archive_reviewed_in_prior_ledger"]!=a["archive_independently_reviewed_for_this_run"]
            or not re.fullmatch(r"[a-f0-9]{40}",h["head_sha"])):
        raise ValueError("run metadata mismatch")
    report=ds["retained_report"]
    if report["path"]!=g["retained_report"] or blob(ROOT/report["path"])!=report["git_blob"]:
        raise ValueError("report checksum mismatch")
    read(ROOT/report["path"])
    for f in (h["workflow"],ds["replay_workflow"]):
        if not f.startswith(".github/workflows/") or not (ROOT/f).is_file():
            raise ValueError("workflow missing")
    design=cal["simulation_design"]
    if (design["model_git_blob"]!=blob(robot_dir/"model.sdf") or design["original_sensors"]!=robot["sensors"]
            or design["chassis_length_m"]!=robot["length_m"] or design["chassis_width_m"]!=robot["width_m"]
            or design["wheel_radius_m"]!=robot["wheel_radius_m"] or design["chassis_mass_kg"]!=robot["mass_kg"]):
        raise ValueError("design mismatch")
    physical=cal["physical_calibration"]
    roles=physical["required"]
    if (physical["status"]!="missing_measured_hardware_evidence" or physical["measurements"] is not None
            or physical["physical_robot_trials"]!=0 or len(roles)<6 or len(roles)!=len(set(roles))):
        raise ValueError("unsupported physical calibration")
    extra=ds.get("new_independent_replay")
    if extra and (blob(ROOT/extra["path"])!=extra["git_blob"] or
                  read(ROOT/extra["path"])["matches_retained_reference"] is not True):
        raise ValueError("independent replay integrity mismatch")
    measured=verify_calibration(calibration_manifest,rid,roles) if calibration_manifest else {"status":"MISSING"}
    return {"id":rid,"status":"HISTORICAL_CONTRACT_VERIFIED","observed_run":h,
            "retained_report":report,"physical_calibration":measured,"physical_dynnav_trials":0,
            "full_real_world_validation":False,"remaining_gate":ds["remaining_gate"],
            "scope":"local evidence integrity only; no new experiment or physical safety certificate"}


def main(rid,robot_dir):
    p=argparse.ArgumentParser(description=f"{rid} real-data evidence check")
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--calibration-manifest",type=Path)
    args=p.parse_args()
    result=validate(rid,robot_dir,args.calibration_manifest)
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(f"{rid}: {result['status']}; physical calibration {result['physical_calibration']['status']}")
    return 0
