"""C06 independent real radio and AGV battery observations, never a joined dataset."""
import argparse
import csv
import hashlib
import json
import math
import statistics
import tempfile
import zipfile
from collections import defaultdict
from datetime import date
from pathlib import Path
from urllib.request import urlopen

SOURCES={
    "agv":("https://zenodo.org/records/7748947/files/dataset.csv?download=1",
           "2faa82bd0c27763d4b12d4c58510a1f5","agv.csv"),
    "radio1":("https://zenodo.org/records/1219249/files/experiment_1.zip?download=1",
           "bb6f569e5ebe5f303d167ee888636631","radio1.zip"),
    "radio2":("https://zenodo.org/records/1219249/files/experiment_2.zip?download=1",
           "4c6a4cb3bc59d629f898411eb6d63d6f","radio2.zip"),
}
MAX_BYTES=128*1024*1024


def verify(path,key):
    url,md5,_=SOURCES[key]
    with path.open("rb") as f:actual=hashlib.file_digest(f,"md5").hexdigest()
    if actual!=md5:raise ValueError("published Zenodo checksum mismatch: "+key)
    with path.open("rb") as f:sha=hashlib.file_digest(f,"sha256").hexdigest()
    return dict(url=url,published_md5=md5,observed_sha256=sha,bytes=path.stat().st_size,license="CC-BY-4.0")


def acquire(root,key):
    root.mkdir(parents=True,exist_ok=True)
    url,_,filename=SOURCES[key]
    path=root/filename
    if not path.exists():
        tmp=path.with_suffix(path.suffix+".part")
        try:
            with urlopen(url,timeout=120) as src,tmp.open("wb") as dst:
                size=0
                while chunk:=src.read(1024*1024):
                    size+=len(chunk)
                    if size>MAX_BYTES:raise ValueError("source download size limit")
                    dst.write(chunk)
            verify(tmp,key)
            tmp.replace(path)
        finally:tmp.unlink(missing_ok=True)
    return path,verify(path,key)


def battery_report(path):
    groups=defaultdict(list)
    with path.open(newline="",encoding="utf-8-sig") as f:
        reader=csv.DictReader(f)
        required={"battery","counter","cycletime","date","mintemperature","maxtemperature","totaldischarge"}
        if not required<=set(reader.fieldnames or []):raise ValueError("AGV source schema mismatch")
        for r in reader:
            ident=r["battery"].strip()
            counter=int(r["counter"]);duration=int(r["cycletime"])
            t=date.fromisoformat(r["date"])
            discharge=float(r["totaldischarge"])
            if not ident or counter<0 or duration<0 or not math.isfinite(discharge) or discharge<0:
                raise ValueError("invalid source battery row")
            groups[ident].append((counter,t,discharge))
    if len(groups)<3:raise ValueError("insufficient independent batteries")
    sequences={};resets=gaps=0
    for ident,rows in groups.items():
        rows.sort(key=lambda r:r[0])
        intervals=[]
        for a,b in zip(rows,rows[1:], strict=False):
            if b[0]<=a[0] or b[1]<a[1]:raise ValueError("duplicate counter or backward date")
            d=b[2]-a[2]
            if d<0:
                resets+=1
                intervals.append(None)
            elif b[0]!=a[0]+1:
                gaps+=1
                intervals.append(None)
            else:intervals.append(d)
        sequences[ident]=intervals
    # Frozen battery-disjoint split; never fit using the held-out battery.
    keys=sorted(groups,key=lambda k:hashlib.sha256(("DynNav-C06-v1:"+k).encode()).hexdigest())
    ntest=max(1,len(keys)//5)
    test=set(keys[:ntest]);train=set(keys[ntest:])
    training=[x for k in train for x in sequences[k] if x is not None]
    if not training:raise ValueError("no valid training increments")
    median=statistics.median(training)
    errors={"train_global_median":[],"previous_observed_increment":[]}
    by_group={}
    for k in sorted(test):
        local={name:[] for name in errors}
        for previous,target in zip(sequences[k],sequences[k][1:], strict=False):
            if previous is None or target is None:continue
            local["train_global_median"].append(abs(median-target))
            local["previous_observed_increment"].append(abs(previous-target))
        for name,values in local.items():errors[name].extend(values)
        by_group[k]={name:dict(n=len(v),mae_Ah=statistics.mean(v) if v else None) for name,v in local.items()}
    if not errors["train_global_median"]:raise ValueError("no valid held-out prediction pairs")
    return dict(rows=sum(map(len,groups.values())),batteries=len(groups),train_batteries=sorted(train),
        test_batteries=sorted(test),observed_counter_gaps=gaps,negative_counter_increments=resets,
        training_increment_median_Ah=median,training_increments=len(training),
        metrics={k:dict(n=len(v),mae_Ah=statistics.mean(v),rmse_Ah=math.sqrt(statistics.mean(x*x for x in v))) for k,v in errors.items()},
        test_per_battery=by_group,
        scope="Published AGV aggregate discharge observations: prediction of adjacent observed cumulative-Ah increments, not power, Wh, travel energy or instantaneous electrical current. No fabricated voltage or conversion. Counter gaps and resets excluded; raw groups disjoint.")


def radio_report(path):
    from rosbags.highlevel import AnyReader
    reports=[]
    with tempfile.TemporaryDirectory() as tmp,zipfile.ZipFile(path) as z:
        members=[i for i in z.infolist() if not i.is_dir() and i.filename.lower().endswith(".bag")]
        if not members or sum(i.file_size for i in members)>2*1024**3:
            raise ValueError("missing or oversized original ROS bag members")
        for i,member in enumerate(members):
            # Never extract arbitrary paths or execute archive content.
            local=Path(tmp)/f"{i}.bag"
            with z.open(member) as src,local.open("wb") as dst:
                while chunk:=src.read(1024*1024):dst.write(chunk)
            with AnyReader([local]) as reader:
                topics={c.id:dict(topic=c.topic,type=c.msgtype,count=0,first_bag_ns=None,last_bag_ns=None,
                     finite_vector_values=0,decoded_numeric_fields=[]) for c in reader.connections}
                for c,t,raw in reader.messages():
                    m=reader.deserialize(raw,c.msgtype);r=topics[c.id]
                    if r["last_bag_ns"] is not None and t<r["last_bag_ns"]:raise ValueError("nonmonotonic ROS bag time")
                    r["count"]+=1
                    if r["first_bag_ns"] is None:r["first_bag_ns"]=int(t)
                    r["last_bag_ns"]=int(t)
                    if c.msgtype.endswith("/Imu"):
                        vals=[getattr(v,k) for v in (m.linear_acceleration,m.angular_velocity) for k in "xyz"]
                    elif c.msgtype.endswith("/Odometry"):
                        vals=[getattr(m.pose.pose.position,k) for k in "xyz"]
                    elif c.msgtype.endswith("/NavSatFix"):
                        vals=[m.latitude,m.longitude,m.altitude]
                    else:vals=[]
                    r["finite_vector_values"]+=sum(math.isfinite(float(v)) for v in vals)
                    if r["count"]==1:
                        # Record actual field names, without guessing radio units or labels.
                        r["decoded_numeric_fields"]=[k for k in getattr(m,"__dataclass_fields__",{})
                             if isinstance(getattr(m,k,None),int | float)]
                rows=list(topics.values())
                if not rows or not sum(r["count"] for r in rows):raise ValueError("empty original recording")
                reports.append(dict(original_member=member.filename,topics=rows))
    return dict(bags=reports,scope="Original recorded mobile-robot radio/localization ROS bags; decoded topic/type/time/field inventory, no assumed RSSI units, clock synchronization, sensor-fusion accuracy or invented labels.")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    report=dict(passed=False,physical_dynnav_trials=0,joint_energy_radio_dataset=False,
                source_provenance={},results={},failures={})
    for key in SOURCES:
        try:
            path,provenance=acquire(args.data,key)
            report["source_provenance"][key]=provenance
            report["results"][key]=battery_report(path) if key=="agv" else radio_report(path)
        except Exception as exc:
            report["failures"][key]=f"{type(exc).__name__}: {exc}"
    report["passed"]=not report["failures"] and len(report["results"])==len(SOURCES)
    (args.out/"report.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    print(json.dumps({k:v for k,v in report.items() if k!="results"},indent=2))
    return 0 if report["passed"] else 1


if __name__=="__main__":
    raise SystemExit(main())
