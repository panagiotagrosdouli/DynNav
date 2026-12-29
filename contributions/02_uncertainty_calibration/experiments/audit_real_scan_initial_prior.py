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
for line in b.decode().splitlines():
    t=line.split()
    if not t or t[0]!='FLASER':continue
    n=int(t[1]);r=np.asarray(t[2:2+n],float)
    assert n==360
    # Raw beam index central sector; angular convention must be verified before deployment.
    sector=r[n//2-30:n//2+30]
    good=sector[np.isfinite(sector)&(sector>0)]
    if len(good)==len(sector):scans.append(float(good.min()));full.append(r)
assert len(scans)>0
d=np.asarray(scans)





# Local ternary map: ray traversals free, endpoints occupied, unobserved unknown.
# Sample every tenth recorded scan; nominal 180-degree geometry remains conditional.
rows=[]
for res in (.05,.1):
    N=int(4/res)*2+1; origin=N//2
    counts=[];caps=[];baseline=[]
    theta=np.linspace(-np.pi/2,np.pi/2,360)
    for scan in full[::10]:
        grid=np.full((N,N),-1,np.int8)
        occupied=[]
        for r,t in zip(scan,theta, strict=False):
            if not np.isfinite(r) or r<=0:continue
            ds=np.arange(0,min(r,4),res/4)
            ix=np.floor(ds*np.cos(t)/res).astype(int)+origin
            iy=np.floor(ds*np.sin(t)/res).astype(int)+origin
            ok=(ix>=0)&(ix<N)&(iy>=0)&(iy<N)
            grid[iy[ok],ix[ok]]=0
            if r<=4:
                i=int(np.floor(r*np.cos(t)/res))+origin
                j=int(np.floor(r*np.sin(t)/res))+origin
                if 0<=i<N and 0<=j<N:occupied.append((j,i))
        for j,i in occupied:grid[j,i]=100
        assert np.all(np.isin(grid,[-1,0,100]))
        counts.append([np.sum(grid==k) for k in (-1,0,100)])
        # Unknown is blocked. Require every cell intersecting the inflated footprint to be free.
        yy,xx=np.indices(grid.shape)
        x=(xx-origin+.5)*res;y=(yy-origin+.5)*res
        R=.25+1.5*.1+res/math.sqrt(2)
        hit=(grid!=0)&(np.abs(y)<=R)&(x>=-R)
        entry=np.where(hit,np.maximum(0,x-np.sqrt(np.maximum(0,R*R-y*y))),np.inf)
        d=min(float(entry.min()),4.)
        cap=min(.4,2*d/(.25+math.sqrt(.25**2+2*d/.6)))
        baseline.append(cap)
        # Explicit conditional prior: current inflated footprint is known clear,
        # except measured occupied cells. Unknown beyond it remains blocked.
        initial=(np.hypot(x,y)<=R)
        blocked=(grid==100)|((grid==-1)&~initial)
        hit=blocked&(np.abs(y)<=R)&(x>=-R)
        entry=np.where(hit,np.maximum(0,x-np.sqrt(np.maximum(0,R*R-y*y))),np.inf)
        d=min(float(entry.min()),4.)
        cap=min(.4,2*d/(.25+math.sqrt(.25**2+2*d/.6)))
        assert cap*.25+cap**2/1.2<=d+1e-12
        assert cap>=baseline[-1]-1e-12
        caps.append(cap)
    row=dict(resolution=res,n=len(caps),mean_unknown_free_occupied=np.mean(counts,axis=0).tolist(),baseline_mean_cap=float(np.mean(baseline)),baseline_stop_fraction=float(np.mean(np.asarray(baseline)==0)),mean_cap=float(np.mean(caps)),stop_fraction=float(np.mean(np.asarray(caps)==0)))
    rows.append(row);print(json.dumps(row))
Path('/tmp/c02_freiburg_initial_prior.json').write_text(json.dumps(rows,allow_nan=False))
