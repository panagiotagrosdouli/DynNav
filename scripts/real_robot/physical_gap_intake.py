"""Offline intake for physically recorded gap evidence. No ROS publishers or actuation.

A valid contract is necessary, never sufficient for independently verified
physical provenance, calibrated instruments, causal inference or safety.
"""
import argparse
import hashlib
import json
import math
import re
import statistics
from collections import Counter, defaultdict
from pathlib import Path

KINDS={"joint_energy_radio","logged_navigation_rl","paired_failure","paired_return"}
SHA=re.compile(r"[a-f0-9]{64}")


def number(x):
    if type(x) not in (int,float) or not math.isfinite(x):
        raise ValueError("finite numeric observation required")
    return float(x)


def ts(x):
    if type(x) is not int or x<0:raise ValueError("integer timestamp ns required")
    return x


def text(x):
    if not isinstance(x,str) or not x.strip():raise ValueError("nonempty documented identity required")
    return x


def load_sources(root,manifest):
    sources={}
    for s in manifest["sources"]:
        name=text(s["id"])
        if name in sources:raise ValueError("duplicate source identity")
        relative=Path(s["path"])
        p=(root/relative).resolve()
        if relative.is_absolute() or not p.is_relative_to(root.resolve()) or not p.is_file():
            raise ValueError("invalid original file path")
        if not SHA.fullmatch(s["sha256"]):raise ValueError("invalid expected source SHA256")
        with p.open("rb") as f:actual=hashlib.file_digest(f,"sha256").hexdigest()
        if actual!=s["sha256"]:raise ValueError("source hash mismatch")
        if s["source_class"]!="operator_attested_physical_recording":
            raise ValueError("not a declared physical source")
        for k in ("robot_id","session_id","site_id","clock_basis","calibration_reference",
                  "license_or_permission","attestation_reference"):
            text(s[k])
        sources[name]={**s,"verified_file_bytes":p.stat().st_size}
    if not sources:raise ValueError("no original physical sources")
    return sources


def reference(row,sources):
    if row["source_id"] not in sources:raise ValueError("unverified source")
    s=sources[row["source_id"]]
    if row["session_id"]!=s["session_id"] or row["robot_id"]!=s["robot_id"] or row["site_id"]!=s["site_id"]:
        raise ValueError("cross-source/session identity mismatch")
    text(row["record_locator"])
    return s


def energy(rows,sources):
    groups=defaultdict(list)
    for r in rows:
        s=reference(r,sources)
        if r["clock_basis"]!=s["clock_basis"] or r["measurement_kind"]!="measured_voltage_current_rssi":
            raise ValueError("synchronized actual measurements required")
        t=ts(r["stamp_ns"]);vt=ts(r["voltage_stamp_ns"]);it=ts(r["current_stamp_ns"]);rt=ts(r["rssi_stamp_ns"])
        # Causal availability, fixed maximum numeric time difference 100 ms.
        if any(not 0<=t-k<=100_000_000 for k in (vt,it,rt)):
            raise ValueError("measurement timestamps are not causal/sufficiently close")
        v,i,signal=map(number,(r["voltage_V"],r["discharge_current_A"],r["rssi_dBm"]))
        if v<=0 or i<0 or not -150<=signal<=0:
            raise ValueError("invalid documented positive-discharge convention or dBm range")
        groups[(r["site_id"],r["robot_id"],r["session_id"],r["source_id"])].append((t,v*i,signal))
    output=[]
    for group,values in groups.items():
        values.sort()
        energy_wh=duration=0.;gaps=0
        for a,b in zip(values,values[1:], strict=False):
            dt=(b[0]-a[0])/1e9
            if dt<=0:raise ValueError("duplicate aligned timestamp")
            if dt>1.0:gaps+=1;continue
            energy_wh+=(a[1]+b[1])*dt/7200
            duration+=dt
        if duration<=0:raise ValueError("no contiguous measured energy intervals")
        output.append(dict(site_id=group[0],robot_id=group[1],session_id=group[2],samples=len(values),
            observed_interval_s=duration,integrated_discharge_Wh=energy_wh,gaps_excluded=gaps,
            median_rssi_dBm=statistics.median(v[2] for v in values)))
    return dict(sessions=output,scope="Numerically paired actual-source voltage/current/RSSI with gap-aware trapezoidal discharge integration; clock and calibration claims still require independent review.")


def rl(rows,sources):
    groups=defaultdict(list)
    for r in rows:
        reference(r,sources)
        if r["action_origin"]!="logged_command" or r["reward_origin"]!="source_logged_reward":
            raise ValueError("require logged commands and original source reward; relabelled rewards are a different experiment")
        text(r["reward_definition_id"]);text(r["episode_id"])
        if type(r["terminal"]) is not bool or type(r["truncated"]) is not bool or r["terminal"] and r["truncated"]:
            raise ValueError("terminal/truncated ambiguity")
        if not isinstance(r["observation"],list) or not isinstance(r["next_observation"],list) or not isinstance(r["action"],list):
            raise ValueError("explicit numeric transitions required")
        if not r["observation"] or not r["action"] or len(r["observation"])!=len(r["next_observation"]):
            raise ValueError("missing transition features")
        for v in r["observation"]+r["next_observation"]+r["action"]+[r["reward"]]:number(v)
        groups[(r["site_id"],r["robot_id"],r["session_id"],r["episode_id"])].append(r)
    if len({r["reward_definition_id"] for r in rows})!=1:raise ValueError("mixed reward definitions")
    summaries=[]
    for k,ep in groups.items():
        ep.sort(key=lambda r:ts(r["stamp_ns"]))
        if any(b["stamp_ns"]<=a["stamp_ns"] or a["next_observation"]!=b["observation"] for a,b in zip(ep,ep[1:], strict=False)):
            raise ValueError("episode transition chain broken")
        if any(r["terminal"] or r["truncated"] for r in ep[:-1]) or not (ep[-1]["terminal"] or ep[-1]["truncated"]):
            raise ValueError("incomplete or multiple terminal boundaries")
        summaries.append(dict(site_id=k[0],robot_id=k[1],session_id=k[2],episode_id=k[3],steps=len(ep),
            logged_return=sum(r["reward"] for r in ep),terminal=ep[-1]["terminal"],truncated=ep[-1]["truncated"]))
    # Strict independent-site grouping; a single site is not called independent.
    sites=sorted({r["site_id"] for r in rows})
    if len(sites)<3:raise ValueError("three distinct sites required for independent train/validation/test intake")
    folds={s:{"train":[k for k in sites if k not in (s,sites[(i+1)%len(sites)])],"validation":sites[(i+1)%len(sites)],"test":s} for i,s in enumerate(sites)}
    # Logged returns are not off-policy performance estimates.
    return dict(episodes=summaries,site_holdout_folds=folds,policy_trained=False,
                scope="Logged action/reward and complete-episode integrity. No PPO, curriculum advantage or counterfactual policy return established.")


def paired(rows,sources,kind):
    groups=defaultdict(list)
    for r in rows:
        reference(r,sources)
        for k in ("pair_id","trial_id","protocol_id","reviewer_a","reviewer_b",
                  "matched_setup_id","intervention_log_locator","ground_truth_locator"):
            text(r[k])
        if r["reviewer_a"]==r["reviewer_b"]:raise ValueError("two distinct reviewer declarations required")
        if r["arm"] not in ("control","intervention") or type(r["observed"]) is not bool:
            raise ValueError("invalid trial arm or observation status")
        start,end=ts(r["start_ns"]),ts(r["end_ns"])
        if end<=start:raise ValueError("invalid physical observation interval")
        if not r["observed"]:
            if r["outcome"]!="censored":raise ValueError("unobserved outcome cannot be failure/success")
        elif r["outcome"] not in ("success","failure"):
            raise ValueError("explicit adjudicated observed outcome required")
        if kind=="paired_return":
            text(r["safe_region_reference"])
            if r["outcome"]=="failure" and not r.get("return_attempt_observed"):
                raise ValueError("unattempted return cannot be called observed failure")
            if r["outcome"]=="success" and not r.get("return_attempt_observed"):
                raise ValueError("success needs observed return attempt")
        else:
            text(r["failure_label_reference"])
        groups[r["pair_id"]].append(r)
    pairs=[]
    for pid,g in groups.items():
        if len(g)!=2 or {r["arm"] for r in g}!={"control","intervention"}:
            raise ValueError("exactly one control and intervention required")
        a,b=sorted(g,key=lambda r:r["arm"])
        for k in ("site_id","robot_id","protocol_id","matched_setup_id"):
            if a[k]!=b[k]:raise ValueError("mismatched physical comparison")
        if a["trial_id"]==b["trial_id"]:raise ValueError("trial reused")
        if kind=="paired_return" and a["safe_region_reference"]!=b["safe_region_reference"]:
            raise ValueError("safe region differs across arms")
        pairs.append(dict(pair_id=pid,site_id=a["site_id"],control=a["outcome"],intervention=b["outcome"]))
    # No causal identification or topology theorem follows from paired labels.
    return dict(pairs=pairs,observed_pairs=sum(p["control"]!="censored" and p["intervention"]!="censored" for p in pairs),
                censored_pairs=sum("censored" in (p["control"],p["intervention"]) for p in pairs),
                transition_counts=dict(Counter(p["control"]+"->"+p["intervention"] for p in pairs)),
                scope="Matched, operator-attested, independently reviewed outcome declarations; no mathematical proof of unreachable return, causal effect or safety certificate.")


def inspect(root,manifest):
    kind=manifest["kind"]
    if kind not in KINDS:raise ValueError("unknown physical evidence gap")
    sources=load_sources(root,manifest)
    p=(root/manifest["derived_rows_path"]).resolve()
    if not p.is_relative_to(root.resolve()) or not p.is_file():raise ValueError("invalid derived rows file")
    with p.open("rb") as f:digest=hashlib.file_digest(f,"sha256").hexdigest()
    if digest!=manifest["derived_rows_sha256"]:raise ValueError("derived rows hash mismatch")
    rows=json.loads(p.read_text())
    if not isinstance(rows,list) or not rows:raise ValueError("no actual observation rows")
    result=energy(rows,sources) if kind=="joint_energy_radio" else rl(rows,sources) if kind=="logged_navigation_rl" else paired(rows,sources,kind)
    return dict(passed=True,kind=kind,rows=len(rows),source_count=len(sources),derived_rows_sha256=digest,
                physical_provenance_independently_verified=False,raw_to_derived_field_parity_verified=False,
                full_real_world_validation=False,actuation_commanded=False,results=result)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--manifest",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    a.out.parent.mkdir(parents=True,exist_ok=True)
    try:r=inspect(a.manifest.parent,json.loads(a.manifest.read_text()))
    except Exception as exc:r=dict(passed=False,failure=f"{type(exc).__name__}: {exc}",full_real_world_validation=False,actuation_commanded=False)
    a.out.write_text(json.dumps(r,indent=2,allow_nan=False)+"\n")
    print(json.dumps(r,indent=2))
    return 0 if r["passed"] else 1


if __name__=="__main__":raise SystemExit(main())
