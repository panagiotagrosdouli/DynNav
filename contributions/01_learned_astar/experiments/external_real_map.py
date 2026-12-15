"""C01 frozen native learned A* on a map derived from real Magazino robot data."""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import platform
import statistics
import subprocess
from urllib.request import urlopen

import numpy as np
from PIL import Image
import yaml

from independent_grid_oracle import shortest_distance

REPO="Ekumen-OS/beluga-demos"
REVISION="c94656855a5ad2a494d89e23f320e77d18d7284a"
BASE="localization/beluga_demo_lidar_localization/maps/magazino_hallway/"
PINS={"map.pgm":(2143023,"138ca56429bc0542625426815cbe132ee433b2a5"),
      "map.yaml":(123,"605abf8d8cf804c3ae69bce5a458a9964ecb215d")}
ROOT=Path(__file__).resolve().parents[3]
CHECKPOINT="1c2ed10296f3aff8eb09341e5682998a66e4b6f6"
TRAIN_MAP_SHA="941f96bf90d7d89dddf76fb4864f45212318d39f2b4f1220318786e53f48f6b0"


def acquire(name):
    n,blob=PINS[name]
    url=f"https://raw.githubusercontent.com/{REPO}/{REVISION}/{BASE}{name}"
    with urlopen(url,timeout=120) as stream:
        raw=stream.read(n+1)
    if len(raw)!=n or hashlib.sha1(f"blob {n}\0".encode()+raw).hexdigest()!=blob:
        raise ValueError("pinned map source mismatch: "+name)
    return raw,dict(url=url,git_blob=blob,bytes=n,sha256=hashlib.sha256(raw).hexdigest())


def grid_variants(pixels):
    """Preserve all original free cells; align crop to 5-cell block lattice.

    Unknown and occupied are both blocked. Coarse blocks are free only
    when every fine pixel is free. Padding never becomes traversable.
    """
    if pixels.ndim!=2 or pixels.dtype!=np.uint8 or not pixels.size:
        raise ValueError("invalid grayscale raster")
    free=(255.-pixels.astype(float))/255.<.196
    ys,xs=np.where(free)
    if len(ys)<2:
        raise ValueError("not enough observed-free cells")
    # ROS y-up already applied by caller. Add one blocked-or-existing
    # cell margin then align outward to whole 5x5 blocks.
    h,w=free.shape
    x0=max(0,(int(xs.min())-1)//5*5)
    y0=max(0,(int(ys.min())-1)//5*5)
    x1=((int(xs.max())+2+4)//5)*5
    y1=((int(ys.max())+2+4)//5)*5
    fine=np.zeros((y1-y0,x1-x0),dtype=bool)
    view=free[y0:min(y1,h),x0:min(x1,w)]
    fine[:view.shape[0],:view.shape[1]]=view
    if int(fine.sum())!=int(free.sum()):
        raise AssertionError("free cells lost in crop")
    if fine.size>2_000_000:
        raise ValueError("crop exceeds production grid limit")
    coarse=fine.reshape(fine.shape[0]//5,5,fine.shape[1]//5,5).all(axis=(1,3))
    return {"native_5cm":fine,"training_resolution_25cm":coarse},[x0,y0]


def check_rows(rows,free):
    """Verify all 64 fixed draws, including unreachable cases and timings."""
    if len(rows)!=64*6*2:
        raise ValueError("incomplete timing rows")
    groups={}
    w=free.shape[1]
    flat=free.ravel()
    for r in rows:
        a={k:int(v) for k,v in r.items()}
        q,rep,mode=a["query"],a["repeat"],a["learned"]
        if not (0<=q<64 and 0<=rep<6 and mode in (0,1)):
            raise ValueError("invalid timing index")
        if (q,rep,mode) in groups:
            raise ValueError("duplicate timing row")
        if (a["order"] not in (0,1) or mode!=(a["order"]+rep+q)%2
                or a["cost"]!=a["bfs_cost"] or a["valid"]!=1
                or a["elapsed_ns"]<0 or a["expansions"]<0 or a["neural_calls"]<0
                or (not mode and a["neural_calls"])):
            raise ValueError("native search/BFS or timing invariant failed")
        s,g=a["start"],a["goal"]
        if not (0<=s<flat.size and 0<=g<flat.size and s!=g and flat[s] and flat[g]):
            raise ValueError("invalid endpoints")
        groups[q,rep,mode]=a
    queries=[]
    independent_costs={}
    for q in range(64):
        pairs=[[groups[q,i,m] for i in range(6)] for m in (0,1)]
        all_rows=pairs[0]+pairs[1]
        if len({(r["start"],r["goal"],r["bfs_cost"]) for r in all_rows})!=1:
            raise ValueError("unpaired endpoint/cost")
        for group in pairs:
            if len({(r["expansions"],r["neural_calls"]) for r in group})!=1:
                raise ValueError("nondeterministic search statistics")
        a,b=pairs[0][0],pairs[1][0]
        key=(min(a["start"],a["goal"]),max(a["start"],a["goal"]))
        if key not in independent_costs:
            independent_costs[key]=shortest_distance(free,*key)
        if independent_costs[key]!=a["bfs_cost"]:
            raise ValueError("native BFS disagrees with independent Python oracle")
        if b["bfs_cost"]>=0 and b["neural_calls"]<=0:
            raise ValueError("learned search did not evaluate checkpoint")
        queries.append(dict(query=q,start_xy=[a["start"]%w,a["start"]//w],
            goal_xy=[a["goal"]%w,a["goal"]//w],bfs_cost=a["bfs_cost"],
            independent_bfs_cost=independent_costs[key],
            baseline_expansions=a["expansions"],learned_expansions=b["expansions"],
            learned_calls=b["neural_calls"],
            baseline_median_ns=statistics.median(r["elapsed_ns"] for r in pairs[0]),
            learned_median_ns=statistics.median(r["elapsed_ns"] for r in pairs[1])))
    reachable=[q for q in queries if q["bfs_cost"]>=0]
    if not reachable:
        raise ValueError("no reachable test queries")
    def summarize(k):
        delta=[q["learned_"+k]-q["baseline_"+k] for q in reachable]
        return dict(median_delta=statistics.median(delta),lower=sum(d<0 for d in delta),
                    equal=sum(d==0 for d in delta),higher=sum(d>0 for d in delta))
    return dict(timed_rows=len(rows),independently_checked_queries=len(queries),
        independent_oracle="Python four-connected BFS; outside timed search",reachable_queries=len(reachable),
        unreachable_queries=len(queries)-len(reachable),
        distinct_endpoint_pairs=len({(tuple(q["start_xy"]),tuple(q["goal_xy"])) for q in queries}),
        reachable_latency_ns=summarize("median_ns"),
        reachable_expansions=summarize("expansions"),queries=queries)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary",required=True,type=Path)
    parser.add_argument("--out",required=True,type=Path)
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=False)
    report=dict(passed=False,contribution="C01",physical_robot_trials=0,
        scope="offline production C++ search, real-data-derived published occupancy map, sampled queries not recorded goals",
        source_revision=subprocess.check_output(["git","-C",str(ROOT),"rev-parse","HEAD"],text=True).strip(),
        model_training_source="LILocBench office",training_map_sha256=TRAIN_MAP_SHA,
        checkpoint_git_blob=CHECKPOINT,model_retrained=False,seed=20261214,
        repeats_per_mode=6,draws_per_grid=64,platform=platform.platform(),maps={})
    try:
        # Validate the frozen model's source identity in this exact checkout.
        original=(ROOT/"experiments/recorded_pilots/atlas.json").read_bytes()
        if hashlib.sha1(f"blob {len(original)}\0".encode()+original).hexdigest()!=CHECKPOINT:
            raise ValueError("checkpoint source changed")
        training=json.loads(original)["source"]
        if training["sha256"]!=TRAIN_MAP_SHA or training["resolution_m"]!=.25:
            raise ValueError("training source identity changed")
        raw,meta=acquire("map.pgm")
        yaml_raw,yaml_meta=acquire("map.yaml")
        cfg=yaml.safe_load(yaml_raw)
        if (cfg["image"]!="map.pgm" or cfg["negate"]!=0 or cfg["resolution"]!=.05
                or cfg["free_thresh"]!=.196 or cfg["occupied_thresh"]!=.65):
            raise ValueError("unexpected published map convention")
        with Image.open(io.BytesIO(raw)) as im:
            if im.mode!="L":
                raise ValueError("not grayscale")
            pixels=np.asarray(im.transpose(Image.Transpose.FLIP_TOP_BOTTOM),dtype=np.uint8)
        report["sources"]={"raster":meta,"yaml":yaml_meta,
            "original_dataset":"https://github.com/magazino/cartographer_magazino",
            "map_release":"https://github.com/Ekumen-OS/beluga-demos",
            "license_boundary":"repository Apache-2.0; raw dataset/map redistribution terms not independently cleared; no raster retained in results"}
        report["original_shape_yx"]=list(pixels.shape)
        report["published_map_metadata"]=cfg
        variants,origin=grid_variants(pixels)
        report["crop_origin_xy_in_original_ros_grid"]=origin
        for name,free in variants.items():
            h,w=free.shape
            payload=f"{w} {h}\n".encode()+np.where(free,0,255).astype(np.uint8).tobytes()
            info=dict(width=w,height=h,free_cells=int(free.sum()),grid_sha256=hashlib.sha256(payload).hexdigest(),
                      resolution_m=.05 if name=="native_5cm" else .25)
            report["maps"][name]=info
            if int(free.sum())<2:
                raise ValueError("insufficient free cells at "+name)
            run=subprocess.run([str(args.binary.resolve())],input=payload,capture_output=True,timeout=360)
            (args.out/(name+".csv")).write_bytes(run.stdout)
            (args.out/(name+".stderr")).write_bytes(run.stderr)
            if run.returncode:
                raise ValueError("native benchmark failed: "+name)
            info.update(check_rows(list(csv.DictReader(io.StringIO(run.stdout.decode()))),free))
        report["passed"]=True
    except (OSError,ValueError,RuntimeError,AssertionError,subprocess.TimeoutExpired) as exc:
        report["blocker"]=f"{type(exc).__name__}: {exc}"
    finally:
        (args.out/"summary.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
        print(json.dumps({**report,"maps":{k:{kk:vv for kk,vv in v.items() if kk!="queries"}
               for k,v in report["maps"].items()}},allow_nan=False))
    return 0 if report["passed"] else 1


if __name__=="__main__":
    raise SystemExit(main())
