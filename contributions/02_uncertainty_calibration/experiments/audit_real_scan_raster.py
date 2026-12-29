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




# Local occupancy raster from observed laser endpoints, not a full free-space map.
a=np.asarray(full)
theta=np.linspace(-np.pi/2,np.pi/2,a.shape[1])
x=a*np.cos(theta);y=a*np.sin(theta)
rows=[]
for resolution in (.025,.05,.1):
    # Cell centers and half-diagonal inflation conservatively enclose endpoints.
    gx=(np.floor(x/resolution)+.5)*resolution
    gy=(np.floor(y/resolution)+.5)*resolution
    for radius in (.03,.1,.2):
        R=.25+1.5*radius
        def clearance(px,py,r):
            hit=(np.abs(py)<=r)&(px>=0)
            entry=np.where(hit,np.maximum(0,px-np.sqrt(np.maximum(0,r*r-py*py))),np.inf)
            return np.where(np.min(np.hypot(px,py),axis=1)<=r,0,np.min(entry,axis=1))
        raw=clearance(x,y,R)
        grid=clearance(gx,gy,R+resolution/math.sqrt(2))
        assert np.all(grid<=raw+1e-10)
        def cap(d):
            m=np.minimum(d,10.)
            return np.minimum(.4,2*m/(.25+np.sqrt(.25**2+2*m/.6)))
        c=cap(grid);ref=cap(raw)
        row=dict(resolution=resolution,radius=radius,n=len(c),mean_cap=float(c.mean()),point_mean_cap=float(ref.mean()),stop_fraction=float(np.mean(c==0)),conservative=True)
        rows.append(row);print(json.dumps(row))
Path('/tmp/c02_freiburg_raster.json').write_text(json.dumps(rows,allow_nan=False))
