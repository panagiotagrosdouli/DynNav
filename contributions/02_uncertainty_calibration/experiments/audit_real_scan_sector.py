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

# Compare central sector widths without assuming an absolute sensor bearing.
rows=[]
for width in (20,40,60,90,120,180,360):
    a=np.asarray(full)[:,180-width//2:180+width//2]
    valid=np.all(np.isfinite(a)&(a>0),axis=1)
    clearance=np.where(valid,np.min(np.where(np.isfinite(a)&(a>0),a,np.inf),axis=1),0)
    for radius in (.03,.1,.2):
        margin=np.maximum(clearance-.25-1.5*radius,0)
        cap=np.minimum(.4,2*margin/(.25+np.sqrt(.25**2+2*margin/.6)))
        assert np.all(cap*.25+cap**2/1.2<=margin+1e-12)
        row=dict(width=width,radius=radius,n=len(cap),invalid=int((~valid).sum()),mean_cap=float(cap.mean()),stop_fraction=float(np.mean(cap==0)),infeasible_fraction=float(np.mean(clearance<.25+1.5*radius)))
        rows.append(row);print(json.dumps(row))
Path('/tmp/c02_freiburg_sector.json').write_text(json.dumps(rows,allow_nan=False))
