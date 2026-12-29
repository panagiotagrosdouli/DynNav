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
poses=[]
for line in b.decode().splitlines():
    t=line.split()
    if not t or t[0]!='FLASER':continue
    n=int(t[1]);r=np.asarray(t[2:2+n],float)
    assert n==360
    # Raw beam index central sector; angular convention must be verified before deployment.
    sector=r[n//2-30:n//2+30]
    good=sector[np.isfinite(sector)&(sector>0)]
    if len(good)==len(sector):scans.append(float(good.min()));full.append(r);poses.append([float(v) for v in t[2+n:5+n]])
assert len(scans)>0
d=np.asarray(scans)







# Audit actual logged pose triplets and timestamps independently of fusion.
records=[]
for line in b.decode().splitlines():
    t=line.split()
    if not t or t[0]!='FLASER':continue
    n=int(t[1]);tail=t[2+n:]
    assert len(tail)>=9
    records.append([float(v) for v in tail[:7]])
a=np.asarray(records);assert np.all(np.isfinite(a))
dt=np.diff(a[:,6]);delta=np.linalg.norm(a[:,:2]-a[:,3:5],axis=1)
step=np.linalg.norm(np.diff(a[:,:2],axis=0),axis=1)
row=dict(n=len(a),nonpositive_dt=int(np.sum(dt<=0)),median_dt=float(np.median(dt)),duration=float(a[-1,6]-a[0,6]),pose_translation_difference_quantiles=np.quantile(delta,[0,.5,.95,1]).tolist(),pose_step_quantiles=np.quantile(step,[0,.5,.95,1]).tolist(),yaw_difference_max=float(np.max(np.abs(np.arctan2(np.sin(a[:,2]-a[:,5]),np.cos(a[:,2]-a[:,5]))))))
print(json.dumps(row));Path('/tmp/c02_freiburg_pose.json').write_text(json.dumps(row,allow_nan=False))
