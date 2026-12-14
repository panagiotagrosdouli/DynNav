from pathlib import Path

import yaml

from scripts.run_correlated_monte_carlo import (
    batch, probability, realized_return, sample_outcomes, scenario, summary,
)

P = yaml.safe_load(Path("experiments/protocols/correlated_hazard_benchmark_v1_1.yaml").read_text())


def test_known_endpoint_probabilities_and_coupling():
    for row in P["scenarios"]:
        grid, _, goal, safe, closures = scenario(row)
        for masses, expected in zip(P["joint_conditions"].values(), [.75,.5,1.], strict=True):
            assert probability(grid,goal,safe,closures,3,masses)==expected
            assert probability(grid,goal,safe,closures,0,masses)==1.
        assert not realized_return(grid,goal,safe,closures,3,3)
        assert realized_return(grid,goal,safe,closures,0,3)


def test_sampling_is_repeatable_and_respects_zero_mass():
    draws=sample_outcomes(20261129,[0.,.5,.5,0.],200)
    assert set(draws)=={1,2}
    assert draws==sample_outcomes(20261129,[0.,.5,.5,0.],200)


def test_small_batch_retains_paired_results_and_plan_ids():
    protocol={**P,"missions_per_seed_condition_scenario":10,"bootstrap_resamples":100}
    b=batch(P["scenarios"][0],"positive_dependence",[.5,0.,0.,.5],20261129,protocol)
    assert len(b["missions"])==10 and len(b["plans"])==9
    for _,outcome,ids,success in b["missions"]:
        assert ids==[0,1,2,3,4,5+outcome]
        assert success[0]==int(outcome!=3)
        assert success[3]==success[5]==1
    s=summary([b],protocol)[0]
    assert all(m["missions"]==10 for m in s["methods"])
