# Anti-collapse graph policy experiment (2026-12-13)

Synthetic exploratory study; not a new real-data benchmark. The selector adds a frozen third branchChoice argument with cumulative work, tree visits and choice count. The policy cannot prune. Previous two-argument callbacks remain compatible. All arms use identical mathematical tie pruning and exact search.

Three paired arms use the prior shallow graph encoder and actor/critic, with zero initial inclusion bias: terminal cost, terminal cost plus local entropy bonus, and cost-to-go plus local entropy bonus. Six models trained on 12 generated maps (walls and random obstacles), two paired seeds per arm, ten epochs. Cost C = expansions + 0.1 tree visits + 0.05 choices, normalized by index cost on the same training map. Terminal target is -(C_end-C_first)/C_index; step target is -(C_end-C_t)/C_index, equivalent to undiscounted negative incremental costs after that decision. The current callback cost includes its own choice charge; this constant does not affect the current action's comparison. The critic predicts that target; actor uses detached advantage plus direct local entropy derivative beta*p*(1-p)*log((1-p)/p), beta=.12 for two arms. This is a local regularizer, not a fully entropy-augmented trajectory-return estimator. Gradient clipping and coefficient bounds retained. All training outcomes are certified; no exhaustive labels used in training.

Evaluation compares classical index and greedy completion, one seeded random policy, frozen previous graph, three deterministic new ensembles and one seeded stochastic ensemble. The three generator families include rooms (held out from new training), not independent physical environments. Same 10 new generated maps for each method; 3 detour-enriched calibration queries per map. Full audit includes the 16-landmark k=4 and k=8 spaces. All policy ranking and preprocessing overhead excluded from A* budget; encoder calls reported. No tuning on evaluation results.

| Policy | A* expansions | Tree visits | Include rate | Mean policy entropy |
|---|---:|---:|---:|---:|
| index | 14185 | 1072 | n/a | n/a |
| greedy_completion | 14148 | 1072 | n/a | n/a |
| random | 15520 | 1260 | 50.08% | 0.6931 |
| old_graph | 14185 | 1072 | 100.00% | 0.4920 |
| terminal | 53621 | 4130 | 0.00% | 0.6841 |
| entropy | 53621 | 4130 | 0.00% | 0.6913 |
| step_entropy | 53621 | 4130 | 0.00% | 0.6912 |
| step_sampled | 15522 | 1260 | 47.84% | 0.6912 |

Exhaustive work 848342, calls 47598; 80 exact checks and 240 budget checks (0, 100, 500). Include rate and entropy are behavior diagnostics, not proof of useful decisions. Stochastic results are single fixed-seed trajectories per map, not a variance estimate. No new LiDAR, measured elapsed time, memory, or physical evidence. Smoke replay twice and telemetry/entropy invariants passed in isolated JS; native CLI and GitHub CI unverified.

## Interpretation

The prior frozen graph chooses inclusion 100% of the time on these maps. All three new deterministic ensembles choose exclusion 100% of the time, despite mean Bernoulli entropies near the maximum. A probability close to 0.5 does not imply diversity after deterministic thresholding. The step-entropy sampled ensemble chooses inclusion 47.84%, but uses 15,522 expansions versus 15,520 for the matched fixed-seed random baseline and 14,148 for classical greedy completion. Thus sampling restores action diversity without demonstrating a learned computational advantage; neither entropy nor the cost-to-go ablation resolves deterministic collapse. All six training runs have higher final than initial mean cost ratio. No stable learning improvement is established. Retain the classical policy as the practical baseline pending native timing and real-map evaluation.

## Reproduce
```sh
node contributions/01_learned_astar/experiments/eval_anti_collapse_policy.mjs
node contributions/01_learned_astar/tests/test_anti_collapse_policy.mjs
```
