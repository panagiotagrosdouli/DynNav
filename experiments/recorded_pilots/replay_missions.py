"""Recompute terminal diagnostics from extracted Actions archives without reading labels as input."""
import json
import sys
from pathlib import Path

import numpy as np


def trace(root,rid,key):
    a=np.loadtxt(root/f'{rid}_{key}.csv',delimiter=',',skiprows=1)
    if not np.isfinite(a).all() or len(a)<2:
        raise ValueError('incomplete trace')
    return a


def relative(a):
    t=a[0,3]
    c,s=np.cos(t),np.sin(t)
    return (a[-1,1:3]-a[0,1:3])@np.array([[c,-s],[s,c]])


def diagnose(folder):
    plans=json.loads((folder/'plans.json').read_text())
    rows=[]
    for rid,plan in plans.items():
        goal=np.array(plan['points_m'][-1])
        wheel=relative(trace(folder,rid,'odometry'))
        world=relative(trace(folder,rid,'ground_truth'))
        error=float(np.linalg.norm(world-goal))
        residual=float(np.linalg.norm(wheel-world))
        rows.append(dict(robot=rid,terminal_miss=error>=.25,error_m=error,
                         wheel_world_discrepancy_m=residual,causal_attribution=None,
                         explanation=f'{rid} ended {error:.4f} m from target. Wheel and world displacements differed by {residual:.4f} m. Cause undetermined.'))
    reference=json.loads((folder/'report.json').read_text())
    for item in rows:
        record=next(r for r in reference['robots'] if r['id']==item['robot'])
        if abs(item['error_m']-record['world_final_error_m'])>1e-6:
            raise ValueError('terminal trace mismatch')
    return dict(revision=reference['source_revision'],records=rows)


def uncertainty(folder):
    world=trace(folder,'C02','ground_truth')
    wheel=trace(folder,'C02','odometry')
    imu=trace(folder,'C02','imu')
    scale=next(r for r in json.loads((folder/'report.json').read_text())['robots']
               if r['id']=='C02')['planner_details']['scale']
    wheel=wheel[(wheel[:,0]>=max(world[0,0],imu[0,0]))&(wheel[:,0]<=min(world[-1,0],imu[-1,0]))]
    def yaw(a):
        return np.interp(wheel[:,0],a[:,0],np.unwrap(a[:,3] if a.shape[1]>2 else a[:,1]))
    residual=yaw(wheel)-yaw(world)
    def score(sigma):
        return dict(coverage_1sigma=float(np.mean(abs(residual)<=sigma)),
                    coverage_2sigma=float(np.mean(abs(residual)<=2*sigma)),
                    mean_sigma_rad=float(sigma.mean()),
                    gaussian_nll=float(np.mean(np.log(sigma*np.sqrt(2*np.pi))+.5*(residual/sigma)**2)))
    sigma=.01+.05*abs(wheel[:,3])
    return dict(samples=len(wheel),wheel_yaw_rmse_rad=float(np.sqrt(np.mean(residual**2))),
                imu_yaw_rmse_rad=float(np.sqrt(np.mean((yaw(imu)-yaw(world))**2))),
                raw=score(sigma),calibrated=score(scale*sigma))


if __name__=='__main__':
    root=Path(sys.argv[1])
    out={str(run):diagnose(root/str(artifact)) for run,artifact in
         [(49293212402,16752194290),(49313398996,16766205516)]}
    out['C02']=uncertainty(root/'16766205516')
    Path(__file__).with_suffix('.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n')
