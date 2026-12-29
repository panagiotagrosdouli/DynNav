"""C12 Nimbus: contribution-owned, read-only simulation diagnostic."""
import sys
from pathlib import Path

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[2]))
sys.path.insert(0,str(HERE.parents[2]/"scripts/dedicated_robot"))
sys.path.insert(0,str(HERE.parent))
from local_research_inputs import run, scan_arrays


def polar_frame(ranges,valid,max_range):
    # Fixed ray indices, first-return radial bins; unknown behind each hit.
    indices=np.linspace(0,len(ranges)-1,16,dtype=int)
    width=max_range/16
    grid=np.full((16,16),.5)
    observed=np.zeros_like(grid,dtype=bool)
    for row,i in enumerate(indices):
        if not valid[i]:
            continue
        hit=min(15,int(ranges[i]/width))
        grid[row,:hit]=0.
        grid[row,hit]=1.
        observed[row,:hit+1]=True
    return grid,observed


def evaluate(rows,clearance):
    from diffusion_occupancy import DiffusionOccupancyConfig, DiffusionOccupancyPredictor
    from risk_map_evaluator import evaluate_risk_map
    ranges,valid=scan_arrays(rows)
    frames=[polar_frame(r,v,rows[0]["range_max"]) for r,v in zip(ranges,valid, strict=False)]
    predictor=DiffusionOccupancyPredictor(DiffusionOccupancyConfig(grid_h=16,grid_w=16,T=8,n_samples=4,history_len=3))
    scores=[]
    # Compare against subsequent sensor-frame returns only, never unseen bins.
    # No motion compensation: stationary read-only diagnostic, not world map.
    for i in range(2,len(frames)-1):
        history=[f[0] for f in frames[i-2:i+1]]
        target,mask=frames[i+1]
        common=mask&frames[i][1]
        if not common.any():
            continue
        risk=predictor.predict_risk(history)
        p=evaluate_risk_map(risk["mean"][common],target[common],risk["cvar_95"][common]).to_dict()
        baseline=evaluate_risk_map(history[-1][common],target[common]).to_dict()
        scores.append(dict(input_stamp_ns=rows[i]["stamp_ns"],target_stamp_ns=rows[i+1]["stamp_ns"],
                           compared_bins=int(common.sum()),untrained_diffusion=p,persistence=baseline))
    if not scores:
        raise ValueError("no jointly observed polar bins")
    return dict(passed=True,scores=scores,
                scope="live Nimbus LiDAR first-return polar bin diagnostic; untrained NumPy score stub ignores conditioning; persistence comparator; no calibrated forecast or dynamic obstacle prediction")


if __name__=="__main__":
    raise SystemExit(run("C12","scan",evaluate))
