"""Train a frozen-CLIP/telemetry outcome classifier and abstain on unknown causes."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
from types import SimpleNamespace

import numpy as np

TRAIN={0,1,2}
CALIBRATION={3}
TEST={4,5}
THRESHOLD=.8
TEMPERATURES=(.5,.75,1.,1.5,2.,3.,4.)


def sigmoid(z):
    return 1./(1.+np.exp(-np.clip(z,-60.,60.)))


def logloss(y,p):
    p=np.clip(p,1e-8,1.-1e-8)
    return float(-np.mean(y*np.log(p)+(1-y)*np.log1p(-p)))


def fit(x,y):
    if set(y)!={0,1} or not np.isfinite(x).all():
        raise ValueError("both observed outcomes and finite training features required")
    mean,scale=x.mean(axis=0),np.maximum(x.std(axis=0),1e-6)
    a=(x-mean)/scale
    w,b=np.zeros(x.shape[1]),0.
    losses=[]
    for _ in range(400):
        p=sigmoid(a@w+b)
        losses.append(logloss(y,p)+.025*float(w@w))
        delta=p-y
        w-=.08*(a.T@delta/len(y)+.05*w)
        b-=.08*float(delta.mean())
    return dict(mean=mean.tolist(),scale=scale.tolist(),weights=w.tolist(),
                bias=b,loss=losses,iterations=400,learning_rate=.08,l2=.05)


def logits(model,x):
    return (x-model["mean"])/model["scale"]@model["weights"]+model["bias"]


def metrics(y,p):
    y,p=np.asarray(y),np.asarray(p)
    if len(y)==0 or y.shape!=p.shape or not np.isfinite(p).all():
        raise ValueError("invalid evaluation data")
    pred=p>=.5
    confidence=np.maximum(p,1-p)
    keep=confidence>=THRESHOLD
    ece=0.
    for i in range(5):
        mask=(confidence>=i/5)&(confidence<(i+1)/5 if i<4 else confidence<=1.)
        if mask.any():
            ece+=float(mask.mean())*abs(float((pred[mask]==y[mask]).mean())-float(confidence[mask].mean()))
    return dict(n=len(y),accuracy=float((pred==y).mean()),brier=float(np.mean((p-y)**2)),
                nll=logloss(y,p),ece_5bins=ece,coverage=float(keep.mean()),retained=int(keep.sum()),
                selective_accuracy=float((pred[keep]==y[keep]).mean()) if keep.any() else None,
                confusion=dict(tp=int(np.sum(pred&(y==1))),fp=int(np.sum(pred&(y==0))),
                               tn=int(np.sum(~pred&(y==0))),fn=int(np.sum(~pred&(y==1)))))


def explanation(row,probability):
    if not 0<=probability<=1 or not math.isfinite(probability):
        raise ValueError("invalid probability")
    assessment="abstain" if max(probability,1-probability)<THRESHOLD else (
        "navigation goal missed" if probability>=.5 else "navigation goal reached")
    return dict(id=row["id"],assessment=assessment,failure_probability=probability,
                facts=dict(mean_wheel_speed_m_s=row["features"][1],mean_command_m_s=row["features"][2],
                           mean_front_clearance_m=row["features"][3],mean_clip_contrast=row["features"][0]),
                image_evidence=row["images"],root_causes=[],
                causal_status="abstain: no independently reviewed causal label",
                corrective_actions=["Review recorded camera, scan and command traces before intervention."],
                unsupported_causal_claims=0)


def load_records(root,marker):
    from PIL import Image
    rows=[]
    for batch in sorted(TRAIN|CALIBRATION|TEST):
        folder=root/f"batch-{batch}"
        frames=json.loads((folder/"frames.json").read_text())
        labels=json.loads((folder/"outcomes.json").read_text())
        for label in labels:
            rid=label["id"]
            if label["batch"]!=batch or label["label_source"]!="independent Gazebo world pose at fixed horizon":
                raise ValueError("unexpected label provenance")
            selected=frames[rid][-3:]
            if len(selected)!=3 or len({r["rgb_time_s"] for r in selected})!=3:
                raise ValueError("missing distinct synchronized frames")
            values,sources=[],[]
            for frame in selected:
                path=(folder/frame["path"]).resolve()
                if not path.is_relative_to(folder.resolve()):
                    raise ValueError("unsafe image path")
                if hashlib.sha256(path.read_bytes()).hexdigest()!=frame["sha256"]:
                    raise ValueError("image checksum mismatch")
                if abs(frame["rgb_time_s"]-frame["odom"][0])>.55 or abs(frame["scan_time_s"]-frame["odom"][0])>.45:
                    raise ValueError("unaligned sensor data")
                with Image.open(path) as image:
                    image=image.convert("RGB")
                    msg=SimpleNamespace(encoding="rgb8",width=image.width,height=image.height,data=image.tobytes())
                observed=marker.estimate(msg,frame["odom"][4],frame["odom"][3])
                values.append([observed["contrast"],frame["odom"][4],frame["command_m_s"],frame["front_clearance_m"]])
                sources.append(dict(path=f"batch-{batch}/{frame['path']}",sha256=frame["sha256"],
                                    timestamp_s=frame["rgb_time_s"]))
            rows.append(dict(id=rid,batch=batch,label=int(label["failed"]),
                             features=np.mean(values,axis=0).tolist(),images=sources,
                             world_terminal_error_m=label["world_terminal_error_m"]))
    if len(rows)!=24 or len({r["id"] for r in rows})!=24:
        raise ValueError("expected 24 robot episodes")
    return rows


def evaluate(rows):
    x=np.asarray([r["features"] for r in rows])
    y=np.asarray([r["label"] for r in rows])
    groups=np.asarray([r["batch"] for r in rows])
    tr,ca,te=(np.isin(groups,list(s)) for s in (TRAIN,CALIBRATION,TEST))
    if any(set(y[mask])!={0,1} for mask in (tr,ca,te)):
        raise ValueError("missing measured class in one group split")
    out=dict(split=dict(train=sorted(TRAIN),calibration=sorted(CALIBRATION),test=sorted(TEST)),
             physical_trials=0,independently_reviewed_cause_labels=0,
             seed=None,deterministic_optimizer=True,threshold=THRESHOLD,
             majority=metrics(y[te],np.full(int(te.sum()),float(y[tr].mean()))),models={})
    test_rows=[r for r,k in zip(rows,te, strict=False) if k]
    for name,columns in (("vision",[0]),("telemetry",[1,2,3]),("fusion",[0,1,2,3])):
        features=x[:,columns]
        model=fit(features[tr],y[tr])
        cal=logits(model,features[ca])
        temp=min(TEMPERATURES,key=lambda t:logloss(y[ca],sigmoid(cal/t)))
        p=sigmoid(logits(model,features[te])/temp)
        result=dict(model=model,columns=columns,temperature=temp,heldout=metrics(y[te],p),
                    predictions=[dict(id=r["id"],probability=float(v),label=r["label"]) for r,v in zip(test_rows,p, strict=False)])
        if name=="fusion":
            result["explanations"]=[explanation(r,float(v)) for r,v in zip(test_rows,p, strict=False)]
        out["models"][name]=result
    return out


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("clip",type=Path)
    parser.add_argument("out",type=Path)
    args=parser.parse_args()
    from marker import Marker
    marker=Marker(args.clip)
    rows=load_records(args.root,marker)
    report=evaluate(rows)
    report["model"]="openai/clip-vit-base-patch32 frozen contrast + fitted logistic head"
    report["weights_sha256"]=marker.spec["weights_sha256"]
    report["feature_names"]=["CLIP prompt contrast","wheel speed","published command","front scan clearance"]
    report["scope"]="retrospective controlled simulator goal-outcome classification; not cause attribution"
    report["episodes"]=rows
    args.out.mkdir(parents=True,exist_ok=True)
    (args.out/"navigation_failure_report.json").write_text(json.dumps(report,indent=2,allow_nan=False))
    print(json.dumps({k:v["heldout"] for k,v in report["models"].items()},indent=2))
