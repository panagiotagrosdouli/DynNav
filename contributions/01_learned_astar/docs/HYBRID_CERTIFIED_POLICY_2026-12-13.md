# Hybrid certified policy selection (2026-12-13)

Synthetic exploratory study. Instead of learning a branch action directly, learn a map/query-set-level selector of existing certified search policies. Default is classical greedy completion, alternatives are index, gap, bound-greedy static ordering and reverse index. The selected policy controls only visitation order. No learned pruning or changes to mathematical bounds, tie rule, or A* budgets. Fallback means selecting the default before search, not racing or restarting an alternative during search.

Counterfactual labels use actual paired executions of all five deterministic policies on the same generated map and three calibration queries. Label y_a=(E_base-E_a)/E_base; E is A* expansions. Each alternative has an ensemble of three 15-8-1 MLP regressors, train-only standardization, fixed seeds and 120 epochs. Features include normalized cardinalities, query path-floor, exact mandatory-expansion bounds of several feasible subsets, and gap/singleton summary statistics. No exact test objective or test counterfactual cost enters feature extraction. Training: 40 maps; separate calibration: 16 maps; both walls/random. Calibration margin m=max(0,max_cal,a(min ensemble prediction - actual gain)). Gate chooses alternative with largest ensemble minimum only if min prediction - m > .03; otherwise defaults. Ungated selector uses mean prediction >0. The envelope is an empirical in-sample calibration correction, not a conformal or probabilistic guarantee, and cannot guarantee no slowdown on new maps. Test seeds disjoint, rooms family held out from training/calibration. The test oracle is retrospective, not deployable, and selects best full-budget alternative on the same test map. Partial budget tests use the chosen full-budget policy, including oracle, not per-budget optimal choice.

Training and calibration expansions total 295464 and 126873, respectively; inference and feature preprocessing excluded from search work. The five paired test runs produce the counterfactual reference, not a claimed online execution strategy. 12 generated evaluation maps including two full 16-landmark spaces; 96 policy/condition exact comparisons and 288 budget checks (0,100,500). Hybrid aliases reuse full paired execution evidence; only five distinct policies per map, not independent samples. Full exhaustive reference 1099028 expansions, 48168 A* calls.

| Policy | A* expansions | Calls | Better than default | Worse than default | Switches |
|---|---:|---:|---:|---:|---:|
| greedy_completion | 57418 | 2656 | 0 | 0 | 0 |
| index | 57451 | 2658 | 0 | 1 | 12 |
| gap | 83308 | 3768 | 2 | 10 | 12 |
| bound_greedy | 83308 | 3768 | 2 | 10 | 12 |
| reverse | 701182 | 31588 | 0 | 12 | 12 |
| ungated | 59638 | 2822 | 0 | 3 | 6 |
| gated | 57418 | 2656 | 0 | 0 | 0 |
| oracle | 57256 | 2645 | 2 | 0 | 2 |

Calibration margin: 64.558050. Gated selection switches 0/12, ungated 6/12. The retrospective oracle is a ceiling on realized savings among these five policies; no learned benefit is established by oracle gains alone. Model weights, features, paired labels, calibration residuals and per-map results retained. No actual LiDAR, physical experiment, wall time, RAM, independent-site generalization or native CI verification. Smoke replay twice and gate/fallback contract passed in isolated JS.

## Interpretation

The default greedy completion is already best or tied in 10/12 evaluation maps. The retrospective best-of-five oracle saves only 162 expansions (0.282% of aggregate default work). The ungated model switches in 6 maps, worsens 3 and improves none, using 3.87% more expansions. The empirical envelope is very wide (64.558 gain units), driven by large relative-loss labels when the baseline is cheap; it vetoes every proposed switch. Thus gated performance equals the default in counted A* work by abstention, not by learned acceleration; its actual feature/inference overhead is additional. No evidence that this calibration margin is a useful confidence estimate, and no advantage of adding the selector in deployment. Future work should prioritize stronger exact bounds, representative real-map replay and measured total runtime; a robust log-ratio target or alternative calibration scheme would require fresh independent evaluation.

## Reproduce
```sh
node contributions/01_learned_astar/experiments/eval_hybrid_certified_policy.mjs
node contributions/01_learned_astar/tests/test_hybrid_certified_policy.mjs
```
