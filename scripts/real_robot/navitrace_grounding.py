"""NaviTrace actual-image/instruction/trace retrieval baseline on held-out countries.

Only public validation labels are used; official hidden test remains untouched.
The score is image-coordinate endpoint distance, not official semantic trace
score, metric motion accuracy, a VLM, or a physical deployment.
"""
import argparse
from collections import Counter
import hashlib
from io import BytesIO
import json
from pathlib import Path

REPO="leggedrobotics/navitrace"
REV="a570aaa0a3798de0e701372a7cde16ec88ce8064"


def evaluate(data):
    import numpy as np
    from PIL import Image
    import pyarrow.parquet as pq
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.preprocessing import normalize
    from huggingface_hub import hf_hub_download

    rows=[];sources=[];ids=set();images=set();reject=Counter()
    for i in range(13):
        name=f"data/validation-{i:05d}-of-00013.parquet"
        p=Path(hf_hub_download(REPO,name,repo_type="dataset",revision=REV,cache_dir=data))
        with p.open("rb") as f:sha=hashlib.file_digest(f,"sha256").hexdigest()
        sources.append(dict(file=name,bytes=p.stat().st_size,sha256=sha))
        # Never load the very large model-generated segmentation masks; not human labels.
        for batch in pq.ParquetFile(p).iter_batches(batch_size=8,columns=["sample_id","task","embodiments","image","ground_truth","metadata"]):
            for r in batch.to_pylist():
                sid=r["sample_id"]
                if not sid or sid in ids:raise ValueError("duplicate or empty sample ID")
                ids.add(sid)
                if "Wheeled Robot" not in r["embodiments"]:
                    reject["wheeled_robot_not_suitable"]+=1;continue
                country=r["metadata"]["country"]
                if not country or str(country).lower()=="unknown":
                    reject["missing_country"]+=1;continue
                raw=r["image"]["bytes"]
                if not raw:raise ValueError("missing original image bytes")
                with Image.open(BytesIO(raw)) as im:
                    rgb=im.convert("RGB");w,h=rgb.size
                    if min(w,h)<2:raise ValueError("invalid image")
                    fingerprint=hashlib.sha256(str(rgb.size).encode()+rgb.tobytes()).hexdigest()
                    if fingerprint in images:reject["duplicate_decoded_image"]+=1;continue
                    images.add(fingerprint)
                    features=np.asarray(rgb.resize((8,8)),dtype=float).ravel()/255
                # Preserve native trace units; no guesses about physical scale.
                paths=[np.asarray(a,dtype=float) for a in r["ground_truth"]["Wheeled Robot"] or []]
                if not paths or any(a.ndim!=2 or a.shape[1]!=2 or len(a)<2 or not np.isfinite(a).all() for a in paths):
                    raise ValueError("invalid expert trace")
                # Dataset documentation specifies 2-D image coordinates. Normalize
                # using image dimensions only if every path fits pixel bounds.
                if any(np.any(a<0) or np.any(a[:,0]>w) or np.any(a[:,1]>h) for a in paths):
                    raise ValueError("trace exceeds declared image bounds; review source coordinate convention")
                if not isinstance(r["task"],str) or not r["task"].strip():raise ValueError("missing instruction")
                rows.append(dict(id=sid,country=country,task=r["task"],features=features,
                                 endpoints=np.array([a[-1]/[w,h] for a in paths])))
    if len(ids)!=502:raise ValueError("unexpected public validation count")
    countries=sorted({r["country"] for r in rows})
    if len(countries)<3:raise ValueError("insufficient independent geographic groups")
    out=[];folds=[]
    for country in countries:
        train=[r for r in rows if r["country"]!=country]
        test=[r for r in rows if r["country"]==country]
        tf=TfidfVectorizer(ngram_range=(1,2),min_df=1)
        txt_train=tf.fit_transform([r["task"] for r in train])
        txt_test=tf.transform([r["task"] for r in test])
        ts=(txt_test@txt_train.T).toarray()
        vtrain=normalize(np.stack([r["features"] for r in train]))
        vtest=normalize(np.stack([r["features"] for r in test]))
        vs=vtest@vtrain.T
        targets=np.stack([r["endpoints"][0] for r in train])
        center=targets.mean(0)
        for i,r in enumerate(test):
            preds={"training_mean":center,"text_only":targets[ts[i].argmax()],
                   "image_only":targets[vs[i].argmax()],
                   "image_text":targets[(.5*ts[i]+.5*vs[i]).argmax()]}
            out.append(dict(id=r["id"],heldout_country=country,
                        endpoint_errors={k:float(np.min(np.linalg.norm(r["endpoints"]-p,axis=1))) for k,p in preds.items()}))
        folds.append(dict(country=country,train=len(train),test=len(test)))
    if len(out)!=len(rows):raise ValueError("holdout coverage mismatch")
    return dict(passed=True,source_repo=REPO,source_revision=REV,license="CC-BY-4.0",sources=sources,
        public_validation_count=len(ids),evaluated_wheeled_scenarios=len(out),rejected=dict(reject),
        country_disjoint_folds=folds,mean_endpoint_error_normalized_image_units={
            k:float(np.mean([r["endpoint_errors"][k] for r in out])) for k in out[0]["endpoint_errors"]},
        rows=out,physical_dynnav_trials=0,scope="Real image and expert annotated image-space path endpoint retrieval baseline, public validation only. Not a VLM, official benchmark score, metric trajectory, or real robot trial.")


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--data",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    try:r=evaluate(a.data)
    except Exception as exc:r=dict(passed=False,source_repo=REPO,source_revision=REV,failure=f"{type(exc).__name__}: {exc}",physical_dynnav_trials=0)
    (a.out/"report.json").write_text(json.dumps(r,indent=2,allow_nan=False)+"\n")
    print(json.dumps({k:v for k,v in r.items() if k not in ("rows","sources")},indent=2))
    return 0 if r["passed"] else 1


if __name__=="__main__":raise SystemExit(main())
