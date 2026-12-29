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
for ttl in (4.,8.):
    counts=[];caps=[];conflicts=[];guarded=[];recent={w:[] for w in (.5,1.,2.)}
    for k in range(40,len(full),40):
        grid=np.full((N,N),-1,np.int8)
        px,py,pa=poses[k]
        seen_free=np.zeros(grid.shape,bool);seen_occ=np.zeros(grid.shape,bool)
        last_occ=np.full(grid.shape,-np.inf)
        for j in range(int(np.searchsorted(stamps,stamps[k]-ttl)),k+1):
            assert 0<=stamps[k]-stamps[j]<=ttl+1e-9
            qx,qy,qa=poses[j]
            ox=(qx-px)*np.cos(pa)+(qy-py)*np.sin(pa)
            oy=-(qx-px)*np.sin(pa)+(qy-py)*np.cos(pa)
            occupied=[]
            for r,t in zip(full[j],theta+qa-pa, strict=False):
                if not np.isfinite(r) or r<=0:continue
                ds=np.arange(0,min(r,4),res/2)
                ix=np.floor((ox+ds*np.cos(t))/res).astype(int)+origin
                iy=np.floor((oy+ds*np.sin(t))/res).astype(int)+origin
                ok=(ix>=0)&(ix<N)&(iy>=0)&(iy<N)
                grid[iy[ok],ix[ok]]=0
                seen_free[iy[ok],ix[ok]]=True
                if r<=4:
                    i=int(np.floor((ox+r*np.cos(t))/res))+origin
                    l=int(np.floor((oy+r*np.sin(t))/res))+origin
                    if 0<=i<N and 0<=l<N:occupied.append((l,i))
            for l,i in occupied:grid[l,i]=100;seen_occ[l,i]=True;last_occ[l,i]=stamps[j]
        conflicts.append(float(np.mean(seen_free&seen_occ)))
        counts.append(np.mean(grid==-1))
        yy,xx=np.indices(grid.shape)
        x=(xx-origin+.5)*res;y=(yy-origin+.5)*res
        R=.4+res/math.sqrt(2)
        hit=(grid!=0)&(np.abs(y)<=R)&(x>=-R)
        entry=np.where(hit,np.maximum(0,x-np.sqrt(np.maximum(0,R*R-y*y))),np.inf)
        d=min(float(entry.min()),4.)
        cap=min(.4,2*d/(.25+math.sqrt(.25**2+2*d/.6)))
        caps.append(cap)
        # Conservative conflict policy: block any cell observed both ways.
        hit=((grid!=0)|(seen_free&seen_occ))&(np.abs(y)<=R)&(x>=-R)
        entry=np.where(hit,np.maximum(0,x-np.sqrt(np.maximum(0,R*R-y*y))),np.inf)
        dg=min(float(entry.min()),4.)
        cg=min(.4,2*dg/(.25+math.sqrt(.25**2+2*dg/.6)))
        assert cg<=cap+1e-12
        guarded.append(cg)
        for w in recent:
            blocked=(grid!=0)|((seen_free&seen_occ)&(stamps[k]-last_occ<=w))
            hit=blocked&(np.abs(y)<=R)&(x>=-R)
            entry=np.where(hit,np.maximum(0,x-np.sqrt(np.maximum(0,R*R-y*y))),np.inf)
            dd=min(float(entry.min()),4.)
            cc=min(.4,2*dd/(.25+math.sqrt(.25**2+2*dd/.6)))
            assert cg<=cc+1e-12 and cc<=cap+1e-12
            recent[w].append(cc)
    row=dict(recent_guard={str(w):dict(mean_cap=float(np.mean(v)),stop_fraction=float(np.mean(np.asarray(v)==0))) for w,v in recent.items()},guarded_mean_cap=float(np.mean(guarded)),guarded_stop_fraction=float(np.mean(np.asarray(guarded)==0)),conflicting_cell_fraction=float(np.mean(conflicts)),ttl_seconds=ttl,n=len(caps),unknown_fraction=float(np.mean(counts)),mean_cap=float(np.mean(caps)),stop_fraction=float(np.mean(np.asarray(caps)==0)))
    rows.append(row);print(json.dumps(row))
Path('/tmp/c02_freiburg_recent_guard.json').write_text(json.dumps(rows,allow_nan=False))
