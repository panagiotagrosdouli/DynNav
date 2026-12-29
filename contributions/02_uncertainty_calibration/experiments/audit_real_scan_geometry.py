"""Real recorded Freiburg FLASER clearance audit; no simulated trajectories."""
import hashlib
import json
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



# Sensitivity to unverified scanner angular convention and mounting.
a=np.asarray(full)
rows=[]
for fov in (180,270,360):
    for yaw in (-10,0,10):
        theta=np.deg2rad(np.linspace(-fov/2,fov/2,a.shape[1])+yaw)
        x=a*np.cos(theta);y=a*np.sin(theta)
        valid=np.all(np.isfinite(a)&(a>0),axis=1)
        for radius in (.03,.1,.2):
            R=.25+1.5*radius
            hit=(np.abs(y)<=R)&(x>=0)
            entry=np.where(hit,np.maximum(0,x-np.sqrt(np.maximum(0,R**2-y**2))),np.inf)
            # Any observed point already inside footprint implies zero clearance.
            d=np.where(valid,np.where(np.min(a,axis=1)<=R,0,np.min(entry,axis=1)),0)
            margin=np.minimum(d,10.)
            cap=np.minimum(.4,2*margin/(.25+np.sqrt(.25**2+2*margin/.6)))
            assert np.all(cap*.25+cap**2/1.2<=margin+1e-12)
            row=dict(fov=fov,yaw=yaw,radius=radius,n=len(cap),mean_cap=float(cap.mean()),stop_fraction=float(np.mean(cap==0)),unbounded=int(np.isinf(d).sum()))
            rows.append(row);print(json.dumps(row))
Path('/tmp/c02_freiburg_geometry.json').write_text(json.dumps(rows,allow_nan=False))
