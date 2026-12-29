"""Defensive offline classification of published NAVBOT25 flow labels. No traffic is generated."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import urllib.request
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

RECORD="18210878"
FEATURES=["Flow Duration","Tot Fwd Pkts","Tot Bwd Pkts","Fwd Pkt Len Mean","Bwd Pkt Len Mean"]

def retrieve(out):
    api="https://zenodo.org/api/records/"+RECORD
    with urllib.request.urlopen(api,timeout=60) as f:meta=json.load(f)
    if str(meta["id"])!=RECORD:raise ValueError("Unexpected record")
    files=meta["files"]
    direct=[f for f in files if f["key"].lower().endswith("navbot25.csv")]
    archives=[f for f in files if f["key"].lower().endswith(".zip")]
    selected=direct[0] if len(direct)==1 else (archives[0] if len(archives)==1 else None)
    if selected is None:raise ValueError("No unambiguous original CSV/archive")
    if not 0<int(selected["size"])<=1_500_000_000:raise ValueError("Source exceeds bounded acquisition size or is empty")
    is_csv = len(direct) == 1
    file=out/("source.csv" if is_csv else "source.zip")
    url=selected["links"]["self"]
    with urllib.request.urlopen(url,timeout=180) as src,file.open("wb") as target:
        remaining = int(selected["size"])
        while remaining:
            chunk = src.read(min(2**20, remaining))
            if not chunk:
                raise ValueError("Truncated source")
            target.write(chunk)
            remaining -= len(chunk)
        if src.read(1):
            raise ValueError("Source exceeds published size")
    if file.stat().st_size!=selected["size"]:raise ValueError("Archive size mismatch")
    method,expected=selected["checksum"].split(":",1)
    h=hashlib.new(method);sha=hashlib.sha256()
    with file.open("rb") as f:
        for chunk in iter(lambda:f.read(2**20),b""):h.update(chunk);sha.update(chunk)
    if h.hexdigest()!=expected:raise ValueError("Published checksum mismatch")
    if is_csv:
        csv=file
    else:
        with zipfile.ZipFile(file) as z:
            names=[n for n in z.namelist() if Path(n).name.lower()=="navbot25.csv"]
            if len(names)!=1:raise ValueError("Expected exactly one merged CSV")
            if z.getinfo(names[0]).file_size > 1_500_000_000:
                raise ValueError("Uncompressed source exceeds bounded acquisition size")
            csv=out/"flows.csv"
            # Extract only the published feature CSV, never packet captures or executable files.
            with z.open(names[0]) as src,csv.open("wb") as target:shutil.copyfileobj(src,target)
    return csv,dict(doi="10.5281/zenodo."+RECORD,source_file=selected["key"],publisher_checksum=selected["checksum"],archive_sha256=sha.hexdigest(),archive_bytes=file.stat().st_size,license=meta["metadata"].get("license"))

def evaluate(csv):
    df=pd.read_csv(csv,low_memory=False)
    df.columns=df.columns.str.strip()
    if df.columns.duplicated().any():raise ValueError("Duplicate column names")
    if not set(FEATURES+["Label"])<=set(df.columns):raise ValueError("Original schema not recognized")
    # Missing labels are not evidence of an anomaly. Fail closed rather than
    # silently turning NaN into the scenario label "nan".
    if df["Label"].isna().any():
        raise ValueError("Missing scenario labels")
    labels=df["Label"].astype(str).str.strip()
    if labels.eq("").any():
        raise ValueError("Empty scenario labels")
    raw=df[FEATURES].apply(pd.to_numeric,errors="coerce").to_numpy(float)
    valid=np.isfinite(raw).all(1)&(raw>=0).all(1)
    excluded_labels={str(k):int(v) for k,v in labels[~valid].value_counts().items()}
    values=np.log1p(raw[valid]);labels=labels[valid].to_numpy()
    normal=np.flatnonzero(np.isin(np.char.lower(labels.astype(str)),["normal","benign","normal traffic"]))
    if len(normal)<100 or len(normal)==len(values):raise ValueError("Missing real normal or anomaly labels")
    # File-order blocked benign split. This is intentionally NOT claimed as
    # a capture-independent split; merged public CSV lacks verified boundaries.
    n=len(normal);fit=normal[:int(.5*n)];cal=normal[int(.5*n):int(.75*n)];test=normal[int(.75*n):]
    center=np.median(values[fit],axis=0);scale=np.median(abs(values[fit]-center),axis=0)
    active=scale>1e-10
    if not active[0] or active.sum()<2:raise ValueError("No valid robust calibration")
    held=np.concatenate([test,np.setdiff1d(np.arange(len(values)),normal)])
    truth=~np.isin(held,normal)
    result={}
    for name,mask in (("duration",np.array([True,False,False,False,False])),("robust_multivariate",active)):
        def scores(ix):return np.max(abs(values[ix][:,mask]-center[mask])/scale[mask],axis=1)
        cutoff=float(np.quantile(scores(cal),.95,method="higher"))
        prediction=scores(held)>cutoff
        tp=int(np.sum(prediction&truth));fp=int(np.sum(prediction&~truth));fn=int(np.sum(~prediction&truth));tn=int(np.sum(~prediction&~truth))
        result[name]=dict(threshold=cutoff,tp=tp,fp=fp,fn=fn,tn=tn,recall=tp/(tp+fn),fpr=fp/(fp+tn),precision=tp/(tp+fp) if tp+fp else None,per_label={str(k):{"rows":int(np.sum(labels[held]==k)),"alarm_rate":float(np.mean(prediction[labels[held]==k]))} for k in sorted(set(labels[held]))})
    return dict(total_rows=len(df),valid_rows=int(valid.sum()),excluded_invalid_feature_rows=int((~valid).sum()),excluded_rows_by_scenario=excluded_labels,label_counts={str(k):int(np.sum(labels==k)) for k in sorted(set(labels))},normal_fit=len(fit),normal_calibration=len(cal),normal_heldout=len(test),models=result,features=FEATURES,scope="defensive offline scenario-associated flow classification; no event-level truth, capture independence, physical mitigation or traffic generation")

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        csv,source=retrieve(Path(d));report=dict(source=source,**evaluate(csv))
    (a.out/"report.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    print("AUTHENTIC_NAVBOT_RESULT "+json.dumps(report,allow_nan=False),flush=True)

if __name__=="__main__":main()
