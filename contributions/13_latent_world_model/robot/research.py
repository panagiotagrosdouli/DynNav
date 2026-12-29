"""C13 Orion: contribution-owned, read-only simulation diagnostic."""
import sys
from pathlib import Path

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[2]))
sys.path.insert(0,str(HERE.parents[2]/"scripts/dedicated_robot"))
sys.path.insert(0,str(HERE.parent))
from local_research_inputs import run, scan_arrays


def evaluate(rows,clearance):
    from latent_world_model import RSSM, RSSMConfig
    from rollout_auditor import audit_rollouts
    ranges,valid=scan_arrays(rows)
    indices=np.linspace(0,1079,64,dtype=int)
    cfg=RSSMConfig(obs_dim=128,hidden_dim=16,latent_dim=8,horizon=4)
    model=RSSM(cfg)
    h=np.zeros(cfg.hidden_dim)
    # This is a stationary observation diagnostic; no measured command stream.
    z=np.zeros(cfg.latent_dim)
    for r,v in zip(ranges,valid, strict=False):
        measured=np.where(v[indices],r[indices]/rows[0]["range_max"],0.)
        obs=np.concatenate([measured,v[indices].astype(float)])
        h=model.recurrent_step(h,z,np.zeros(2))
        z,_,_=model.posterior(h,obs)
    sequences={"stationary":[np.zeros(2) for _ in range(4)],
               "forward_hypothesis":[np.array([.1,0.]) for _ in range(4)],
               "turn_hypothesis":[np.array([0.,.2]) for _ in range(4)]}
    result=[r.to_dict() for r in audit_rollouts(model,h,z,sequences)]
    return dict(passed=len(result)==3 and sum(r["selected"] for r in result)==1,
                observed_scans=len(rows),rollouts=result,
                scope="live Orion scan-conditioned posterior and hypothetical sequences in random-weight RSSM; zero-action assumption, no trained dynamics or executed rollout")


if __name__=="__main__":
    raise SystemExit(run("C13","scan",evaluate))
