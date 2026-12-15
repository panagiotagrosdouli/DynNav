"""C21/C22: actual Earth Rover Mini logged commands and wheel RPM, no fake rewards."""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path, PurePosixPath
import re
import tarfile

REPO="BitRobot/FrodoBots-Mini-4K"
REV="6895fb676592f7bdb8d1b227c091c365a792c5f4"


def file_record(p,name):
    with p.open("rb") as f:sha=hashlib.file_digest(f,"sha256").hexdigest()
    return dict(name=name,bytes=p.stat().st_size,sha256=sha)


def controls(raw):
    import numpy as np
    keys=["linear","angular","rpm_1","rpm_2","rpm_3","rpm_4","timestamp"]
    rd=csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
    if not set(keys)<=set(rd.fieldnames or []):raise ValueError("unexpected control CSV schema")
    rows=[];invalid=0
    for r in rd:
        try:
            vals=[float(r[k]) for k in keys]
            if not all(math.isfinite(x) for x in vals):raise ValueError()
        except (ValueError,TypeError):
            invalid+=1;continue
        rows.append(vals)
    if len(rows)<200:raise ValueError("insufficient valid control samples")
    a=np.asarray(rows)
    # No interpolation across missing values, and no inferred units of commands.
    if np.any(np.diff(a[:,-1])<0):raise ValueError("backward source timestamps")
    keep=np.r_[True,np.diff(a[:,-1])>0]
    return a[keep],dict(raw_rows=len(rows)+invalid,invalid_rows=invalid,duplicate_stamp_rows=int((~keep).sum()))


def evaluate(cache):
    import numpy as np
    import pyarrow.parquet as pq
    from sklearn.linear_model import Ridge
    from huggingface_hub import hf_hub_download

    def get(name):
        return Path(hf_hub_download(REPO,name,repo_type="dataset",revision=REV,cache_dir=cache))
    m=get("metadata.parquet")
    records=pq.read_table(m,columns=["folder","ride_id","device_ref_id","country","shard","has_control"]).to_pylist()
    chosen=[]
    for r in sorted(records,key=lambda r:hashlib.sha256(("DynNav-C21C22-v1:"+str(r["ride_id"])).encode()).hexdigest()):
        if not r["has_control"] or not r["device_ref_id"] or not r["country"] or str(r["country"]).lower()=="unknown":continue
        if any(r[k]==s[k] for s in chosen for k in ("device_ref_id","country","shard")):continue
        chosen.append(r)
        if len(chosen)==3:break
    if len(chosen)!=3:raise ValueError("no deterministic distinct robot/country/shard selection")
    sources=[file_record(m,"metadata.parquet")];data=[]
    for r in chosen:
        shard=str(r["shard"])
        if not re.fullmatch(r"data/minirover-\d{4}\.tar",shard):
            raise ValueError("unexpected publisher shard name")
        folder=str(r["folder"])
        if PurePosixPath(folder).name!=folder or not folder.startswith("ride_"):raise ValueError("unexpected folder")
        p=get(shard);sources.append(file_record(p,shard))
        with tarfile.open(p,"r:") as t:
            members=[i for i in t if i.isfile() and PurePosixPath(i.name).parent.as_posix()==folder
                     and PurePosixPath(i.name).name.startswith("control_data_") and i.name.endswith(".csv")]
            if len(members)!=1 or members[0].size>64*1024*1024:raise ValueError("missing or oversized original control CSV")
            raw=t.extractfile(members[0]).read()
        a,stats=controls(raw)
        # One-step forecast using measured current wheel speeds and logged command.
        # Only adjacent source times <= 0.3 s; no synthetic reward or action.
        dt=np.diff(a[:,-1]);keep=(dt>0)&(dt<=.3)
        x=a[:-1,:6][keep];y=a[1:,2:6][keep]
        if len(x)<100:raise ValueError("insufficient contiguous original transitions")
        data.append(dict(ride_id=str(r["ride_id"]),robot=str(r["device_ref_id"]),country=r["country"],
                         control_sha256=hashlib.sha256(raw).hexdigest(),stats=stats,x=x,y=y))
    folds=[]
    for test in data:
        train=[d for d in data if d is not test]
        model=Ridge(alpha=1.0).fit(np.concatenate([d["x"] for d in train]),np.concatenate([d["y"] for d in train]))
        def rmse(pred):return float(np.sqrt(np.mean((pred-test["y"])**2)))
        folds.append(dict(heldout_robot=test["robot"],heldout_country=test["country"],heldout_ride=test["ride_id"],
            train_robots=[d["robot"] for d in train],test_transitions=len(test["x"]),
            persistence_wheel_rpm_rmse=rmse(test["x"][:,2:6]),logged_command_wheel_rpm_rmse=rmse(model.predict(test["x"]))))
    return dict(passed=True,source_repo=REPO,source_revision=REV,license="CC-BY-SA-4.0",sources=sources,
        rides=[{k:v for k,v in d.items() if k not in ("x","y")} for d in data],
        robot_country_disjoint_folds=folds,reward_available=False,offline_rl_trained=False,physical_dynnav_trials=0,
        scope="Three real teleoperated rides, actual logged linear/angular commands and wheel RPM. One-step observational dynamics baseline only; no reward, inferred safe action, policy efficacy, or physical DynNav deployment.")


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--data",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    try:r=evaluate(a.data)
    except Exception as exc:r=dict(passed=False,source_repo=REPO,source_revision=REV,failure=f"{type(exc).__name__}: {exc}",physical_dynnav_trials=0)
    (a.out/"report.json").write_text(json.dumps(r,indent=2,allow_nan=False)+"\n")
    print(json.dumps(r,indent=2))
    return 0 if r["passed"] else 1


if __name__=="__main__":raise SystemExit(main())
