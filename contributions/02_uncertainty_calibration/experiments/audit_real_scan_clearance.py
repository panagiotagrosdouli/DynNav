"""Real recorded Freiburg FLASER clearance audit; no simulated trajectories."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

b=Path(sys.argv[1]).read_bytes()
assert hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()=='623a2c6ded99c1fb4c0b1ef7697547bec08cf32d'
scans=[]
for line in b.decode().splitlines():
    t=line.split()
    if not t or t[0]!='FLASER':continue
    n=int(t[1]);r=np.asarray(t[2:2+n],float)
    assert n==360
    # Raw beam index central sector; angular convention must be verified before deployment.
    sector=r[n//2-30:n//2+30]
    good=sector[np.isfinite(sector)&(sector>0)]
    if len(good)==len(sector):scans.append(float(good.min()))
assert len(scans)>0
d=np.asarray(scans)
rows=[]
for footprint in (.15,.25,.35):
    for radius in (.03,.1,.2):
        for factor in (1.,1.5,2.):
            margin=np.maximum(d-footprint-radius*factor,0)
            cap=np.minimum(.4,2*margin/(.25+np.sqrt(.25**2+2*margin/.6)))
            assert np.all(cap*.25+cap**2/1.2<=margin+1e-12)
            row=dict(n=len(d),footprint=footprint,radius=radius,factor=factor,mean_cap=float(cap.mean()),stop_fraction=float(np.mean(cap==0)),clearance_p05=float(np.quantile(d,.05)))
            rows.append(row);print(json.dumps(row))
Path('/tmp/c02_freiburg_clearance.json').write_text(json.dumps(rows,allow_nan=False))
