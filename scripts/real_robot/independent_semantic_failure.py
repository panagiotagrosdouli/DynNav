"""Independent authentic-source evaluations; never synthesize missing labels."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
from urllib.request import urlopen, Request

ROBONAR="https://huggingface.co/datasets/robonar/robonar/resolve/94a16bbea48bfacf8f0c9d0735a93f9e269db6cf/annotations.json"
NYU="https://horatio.cs.nyu.edu/mit/silberman/nyu_depth_v2/nyu_depth_v2_labeled.mat"
SPLIT="https://horatio.cs.nyu.edu/mit/silberman/indoor_seg_sup/splits.mat"


def acquire(url,path,limit):
    path.parent.mkdir(parents=True,exist_ok=True)
    if not path.exists():
        part=path.with_suffix(path.suffix+".part")
        try:
            with urlopen(Request(url,headers={"User-Agent":"DynNav-research/1.0"}),timeout=120) as src,part.open("wb") as dst:
                size=0
                while chunk:=src.read(1024*1024):
                    size+=len(chunk)
                    if size>limit:raise ValueError("source exceeds bounded size")
                    dst.write(chunk)
            part.replace(path)
        finally:part.unlink(missing_ok=True)
    if not 0<path.stat().st_size<=limit:raise ValueError("source size invalid")
    with path.open("rb") as f:sha=hashlib.file_digest(f,"sha256").hexdigest()
    return dict(url=url,bytes=path.stat().st_size,sha256=sha,hash_scope="observed acquired bytes; not a publisher checksum")


def annotation_report(path):
    def unique(pairs):
        result={}
        for k,v in pairs:
            if k in result:raise ValueError("duplicate annotation key")
            result[k]=v
        return result
    raw=json.loads(path.read_text(),object_pairs_hook=unique)
    rows=[];anomalies=[]
    for eid,row in raw.items():
        m=re.fullmatch(r"rosbag2_(\d{4})_(\d{2})_(\d{2})-\d{2}_\d{2}_\d{2}",eid)
        if not m:raise ValueError("unexpected recording identity")
        day="-".join(m.groups())
        task=row["task_instruction"]
        if not isinstance(task,str) or not task.strip():raise ValueError("missing task instruction")
        events=row["failures"]
        if not isinstance(events,list):raise ValueError("missing failure list")
        stamps=[]
        for i,event in enumerate(events):
            # The pinned source has an actual plural-key variant. Preserve the
            # original text and report the schema anomaly; do not infer a label.
            aliases=[k for k in ("failure_explanation","failure_explanations") if k in event]
            if not aliases or any(not isinstance(event[k],str) or not event[k].strip() for k in aliases):
                raise ValueError(f"missing expert explanation: {eid}:{i}")
            if len(aliases)==2 and event[aliases[0]]!=event[aliases[1]]:
                raise ValueError(f"conflicting explanation fields: {eid}:{i}")
            if "failure_explanations" in aliases:
                anomalies.append(dict(episode=eid,event=i,original_key="failure_explanations"))
            for k in ("timestamp","recovery_description"):
                if not isinstance(event.get(k),str) or not event[k].strip():
                    raise ValueError(f"missing expert annotation field {k}: {eid}:{i}")
            t=event["timestamp"]
            match=re.fullmatch(r"(\d+)[:;](\d{2})",t)
            if not match or int(match[2])>=60:raise ValueError("unrecognized failure timestamp")
            if ";" in t:anomalies.append(dict(episode=eid,event=i,raw_timestamp=t))
            stamps.append(60*int(match[1])+int(match[2]))
        if stamps!=sorted(stamps):raise ValueError("nonordered annotations")
        # No text keywords are turned into a causal category or physical recovery label.
        rows.append(dict(episode=eid,day=day,task=task,annotated=bool(events),event_times_s=stamps))
    if not rows:raise ValueError("empty annotation source")
    days=sorted({r["day"] for r in rows})
    if len(days)<2:raise ValueError("need distinct acquisition days")
    folds=[];predictions=[]
    for day in days:
        train=[r for r in rows if r["day"]!=day];test=[r for r in rows if r["day"]==day]
        p=(sum(r["annotated"] for r in train)+1)/(len(train)+2)
        errors=[]
        for r in test:
            # Prospective baseline uses only collection-day-disjoint training prevalence.
            errors.append((p-int(r["annotated"]))**2)
            predictions.append(dict(episode=r["episode"],heldout_day=day,p_annotation=p,label=int(r["annotated"])))
        folds.append(dict(day=day,train=len(train),test=len(test),brier=sum(errors)/len(errors)))
    return dict(episodes=len(rows),episodes_with_annotation=sum(r["annotated"] for r in rows),
        annotated_events=sum(len(r["event_times_s"]) for r in rows),format_anomalies=anomalies,
        day_disjoint_folds=folds,annotation_brier=sum((r["p_annotation"]-r["label"])**2 for r in predictions)/len(predictions),
        predictions=predictions,rows=[{k:v for k,v in r.items() if k!="task"} for r in rows],
        publisher_card_counts=dict(demonstrations=70,failures=76,navigation_failures=12),
        scope="Original expert annotation JSON; no sensor inputs, independently verified interventions, actual recovery outcome, causal identification or failure explanation model performance. Empty list is absence of annotation, not verified success.")


def nyu_report(path,split_path):
    import h5py
    import numpy as np
    from scipy.io import loadmat
    from sklearn.linear_model import SGDClassifier
    from sklearn.metrics import confusion_matrix
    # Fixed training and test indices published with the dataset; never fit on test.
    sp=loadmat(split_path)
    train=np.asarray(sp["trainNdxs"]).ravel().astype(int)-1
    test=np.asarray(sp["testNdxs"]).ravel().astype(int)-1
    if len(train)!=795 or len(test)!=654 or len(set(train)|set(test))!=1449 or set(train)&set(test) or min(np.r_[train,test])!=0 or max(np.r_[train,test])!=1448:
        raise ValueError("official NYU split mismatch")
    with h5py.File(path,"r") as f:
        if f["images"].shape!=(1449,3,640,480) or f["labels"].shape!=(1449,640,480) or f["rawDepths"].shape!=f["labels"].shape:
            raise ValueError("unexpected original NYU HDF5 layout")
        def text(ref):
            return "".join(chr(int(v)) for v in np.asarray(f[ref]).ravel())
        names=[text(r) for r in np.asarray(f["names"]).ravel()]
        scenes=[text(r) for r in np.asarray(f["scenes"]).ravel()]
        if len(scenes)!=1449 or set(scenes[i] for i in train)&set(scenes[i] for i in test):
            raise ValueError("official scene disjointness failed")
        # Fixed, interpretable vocabulary, no test-selected classes. Pixel masks remain original.
        wanted=["wall","floor","ceiling","door","chair","table"]
        if any(n not in names for n in wanted):raise ValueError("missing named original semantic class")
        lut={names.index(n)+1:i for i,n in enumerate(wanted)}
        def sample(ids):
            xs=[];ys=[];frame_counts=[]
            for i in sorted(ids):
                rgb=np.asarray(f["images"][i]).transpose(2,1,0)[::8,::8]
                depth=np.asarray(f["rawDepths"][i]).T[::8,::8]
                labels=np.asarray(f["labels"][i]).T[::8,::8]
                yy,xx=np.indices(depth.shape)
                valid=np.isfinite(depth)&(depth>0)&(depth<=10)
                target=np.full(labels.shape,-1,dtype=int)
                for k,v in lut.items():target[labels==k]=v
                valid&=target>=0
                x=np.column_stack((rgb[valid].astype(float)/255,depth[valid]/10,
                                   xx[valid]/max(1,depth.shape[1]-1),yy[valid]/max(1,depth.shape[0]-1)))
                xs.append(x);ys.append(target[valid]);frame_counts.append(int(valid.sum()))
            return np.concatenate(xs),np.concatenate(ys),frame_counts
        x,y,ntrain=sample(train);z,t,ntest=sample(test)
        if set(y)!=set(range(len(wanted))) or set(t)!=set(range(len(wanted))):raise ValueError("class support missing")
        model=SGDClassifier(loss="log_loss",random_state=2026,max_iter=30,tol=1e-4,class_weight="balanced")
        model.fit(x,y)
        majority=np.bincount(y).argmax()
        def metric(p):
            c=confusion_matrix(t,p,labels=np.arange(len(wanted)))
            iou=c.diagonal()/(c.sum(0)+c.sum(1)-c.diagonal())
            return dict(accuracy=float((p==t).mean()),mean_iou=float(iou.mean()),iou=dict(zip(wanted,iou.tolist())),confusion=c.tolist())
        return dict(train_frames=len(train),test_frames=len(test),train_scenes=len({scenes[i] for i in train}),
            test_scenes=len({scenes[i] for i in test}),scene_disjoint=True,classes=wanted,
            train_pixels=len(y),test_pixels=len(t),test_frames_with_class_pixels=sum(n>0 for n in ntest),
            majority=metric(np.full(len(t),majority)),rgb_raw_depth_position=metric(model.predict(z)),
            scope="Six original semantic classes on valid raw-depth pixels, fixed stride 8; lightweight RGB/depth/pixel-position baseline. Not full NYU40, a VLM, language grounding, geometric topological mapping or metric navigation.")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--mode",choices=("robonar","nyu"),required=True)
    p.add_argument("--data",type=Path,required=True);p.add_argument("--out",type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    report=dict(passed=False,mode=a.mode,physical_dynnav_trials=0,sources={})
    try:
        if a.mode=="robonar":
            path=a.data/"annotations.json";report["sources"]["annotations"]=acquire(ROBONAR,path,2*1024**2)
            report["results"]=annotation_report(path)
        else:
            path=a.data/"nyu_depth_v2_labeled.mat";sp=a.data/"splits.mat"
            report["sources"]["labeled"]=acquire(NYU,path,4*1024**3)
            report["sources"]["split"]=acquire(SPLIT,sp,2*1024**2)
            report["results"]=nyu_report(path,sp)
        report["passed"]=True
    except Exception as exc:report["failure"]=f"{type(exc).__name__}: {exc}"
    (a.out/"report.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    print(json.dumps({k:v for k,v in report.items() if k!="results"},indent=2))
    return 0 if report["passed"] else 1


if __name__=="__main__":raise SystemExit(main())
