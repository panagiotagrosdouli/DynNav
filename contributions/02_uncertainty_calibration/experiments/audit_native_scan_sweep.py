"""Real recorded Freiburg FLASER clearance audit; no simulated trajectories."""
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np

b=Path(sys.argv[1]).read_bytes()
assert hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()=='623a2c6ded99c1fb4c0b1ef7697547bec08cf32d'
scans=[]
full=[]
poses=[]
stamps=[]
for line in b.decode().splitlines():
    t=line.split()
    if not t or t[0]!='FLASER':continue
    n=int(t[1]);r=np.asarray(t[2:2+n],float)
    assert n==360
    # Raw beam index central sector; angular convention must be verified before deployment.
    sector=r[n//2-30:n//2+30]
    good=sector[np.isfinite(sector)&(sector>0)]
    if len(good)==len(sector):scans.append(float(good.min()));full.append(r);poses.append([float(v) for v in t[2+n:5+n]]);stamps.append(float(t[8+n]))
assert len(scans)>0
d=np.asarray(scans)






# CARMEN FLASER first pose triplet interpreted as laser pose.
# Causal fusion of past scans in current laser frame.
poses=np.asarray(poses);assert poses.shape==(len(full),3)
assert np.all(np.isfinite(poses))
res=.1;N=81;origin=40
theta=np.linspace(-np.pi/2,np.pi/2,360)
rows=[]
assert np.all(np.diff(stamps)>0)
import subprocess
import time

exe='/tmp/c02_native_fusion'
subprocess.run(['g++','-O3','-std=c++17',str(Path(__file__).with_name('native_scan_fusion.cpp')),'-o',exe],check=True)
proc=subprocess.Popen([exe],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
for ttl in (4.,8.):
    counts=[];caps=[];diff=[];native_times=[];python_times=[];cap_diff=[];stop_diff=[];sweep=[]
    for k in range(40,len(full),40):
        grid=np.full((N,N),-1,np.int8)
        px,py,pa=poses[k]
        payload=[]
        py_start=time.perf_counter()
        for j in range(int(np.searchsorted(stamps,stamps[k]-ttl)),k+1):
            assert 0<=stamps[k]-stamps[j]<=ttl+1e-9
            qx,qy,qa=poses[j]
            ox=(qx-px)*np.cos(pa)+(qy-py)*np.sin(pa)
            oy=-(qx-px)*np.sin(pa)+(qy-py)*np.cos(pa)
            payload.append(' '.join(map(str,[ox,oy,qa-pa,*full[j]])))
            occupied=[]
            for r,t in zip(full[j],theta+qa-pa, strict=False):
                if not np.isfinite(r) or r<=0:continue
                ds=np.arange(0,min(r,4),res/2)
                ix=np.floor((ox+ds*np.cos(t))/res).astype(int)+origin
                iy=np.floor((oy+ds*np.sin(t))/res).astype(int)+origin
                ok=(ix>=0)&(ix<N)&(iy>=0)&(iy<N)
                grid[iy[ok],ix[ok]]=0
                if r<=4:
                    i=int(np.floor((ox+r*np.cos(t))/res))+origin
                    l=int(np.floor((oy+r*np.sin(t))/res))+origin
                    if 0<=i<N and 0<=l<N:occupied.append((l,i))
            for l,i in occupied:grid[l,i]=100
        python_times.append(time.perf_counter()-py_start)
        start=time.perf_counter()
        proc.stdin.write(str(len(payload))+'\n'+'\n'.join(payload)+'\n');proc.stdin.flush()
        native=np.fromstring(proc.stdout.readline(),sep=' ',dtype=int).reshape(grid.shape)
        native_times.append(time.perf_counter()-start)
        diff.append(float(np.mean(native!=grid)))
        counts.append(np.mean(grid==-1))
        yy,xx=np.indices(grid.shape)
        x=(xx-origin+.5)*res;y=(yy-origin+.5)*res
        R=.4+res/math.sqrt(2)
        hit=(grid!=0)&(np.abs(y)<=R)&(x>=-R)
        entry=np.where(hit,np.maximum(0,x-np.sqrt(np.maximum(0,R*R-y*y))),np.inf)
        d=min(float(entry.min()),4.)
        cap=min(.4,2*d/(.25+math.sqrt(.25**2+2*d/.6)))
        caps.append(cap)
        hit=(native!=0)&(np.abs(y)<=R)&(x>=-R)
        entry=np.where(hit,np.maximum(0,x-np.sqrt(np.maximum(0,R*R-y*y))),np.inf)
        dn=min(float(entry.min()),4.)
        cn=min(.4,2*dn/(.25+math.sqrt(.25**2+2*dn/.6)))
        cap_diff.append(abs(cn-cap))
        stop_diff.append((cn==0)!=(cap==0))
        for radius in (.03,.1,.2):
            for footprint in (.15,.25,.35):
                rr=footprint+1.5*radius+res/math.sqrt(2)
                vals=[]
                for gg in (grid,native):
                    hh=(gg!=0)&(np.abs(y)<=rr)&(x>=-rr)
                    ee=np.where(hh,np.maximum(0,x-np.sqrt(np.maximum(0,rr*rr-y*y))),np.inf)
                    dd=min(float(ee.min()),4.)
                    vals.append(min(.4,2*dd/(.25+math.sqrt(.25**2+2*dd/.6))))
                sweep.append((abs(vals[0]-vals[1]),(vals[0]==0)!=(vals[1]==0)))
    row=dict(sweep_n=len(sweep),sweep_max_difference=float(max(v[0] for v in sweep)),sweep_stop_disagreements=int(sum(v[1] for v in sweep)),median_python_s=float(np.median(python_times)),max_cap_difference=float(np.max(cap_diff)),mean_cap_difference=float(np.mean(cap_diff)),stop_disagreements=int(np.sum(stop_diff)),mean_cell_disagreement=float(np.mean(diff)),max_cell_disagreement=float(np.max(diff)),median_native_roundtrip_s=float(np.median(native_times)),ttl_seconds=ttl,n=len(caps),unknown_fraction=float(np.mean(counts)),mean_cap=float(np.mean(caps)),stop_fraction=float(np.mean(np.asarray(caps)==0)))
    rows.append(row);print(json.dumps(row))
Path('/tmp/c02_freiburg_native_sweep.json').write_text(json.dumps(rows,allow_nan=False))
