"""C14 Socrates: contribution-owned, read-only simulation diagnostic."""
import sys
from pathlib import Path

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[2]))
sys.path.insert(0,str(HERE.parents[2]/"scripts/dedicated_robot"))
sys.path.insert(0,str(HERE.parent))
from local_research_inputs import run, scan_arrays


def evaluate(rows,clearance):
    from causal_risk import NavigationSCM
    ranges,valid=scan_arrays(rows)
    common=valid[0]&valid[-1]
    if not common.any():
        raise ValueError("no comparable measured ray")
    # Declared scalar proxy, not identified structural noise or a failure label.
    residual=float(np.median(np.abs(ranges[-1,common]-ranges[0,common])))
    proxy=residual/.05
    scm=NavigationSCM()
    noise={"sensor_noise":proxy}
    observed=scm.observational_query(noise)
    repaired=scm.counterfactual_query(noise,{"sensor_noise":0.})
    ranking=scm.root_cause_ranking(noise,n_samples=16)
    return dict(passed=True,common_rays=int(common.sum()),median_range_change_m=residual,
                proxy_scale_m=.05,modeled_observation=observed,modeled_intervention=repaired,
                model_collision_difference=observed["collision"]-repaired["collision"],model_ranking=ranking,
                scope="live Socrates scan change used as declared SCM proxy; hypothetical paired model queries only, no causal identification or observed failure")


if __name__=="__main__":
    raise SystemExit(run("C14","scan",evaluate))
