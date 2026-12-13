# C01 — graph-conditioned landmark selection (2026-12-13)

Exploratory extension of PR #345. Candidate graph has 16 FPS landmark nodes; each has four outgoing nearest-neighbor edges, weighted by normalized inverse distance. Compare geodesic (exact BFS map distances) and Euclidean graph, plus local-only MLP. A fixed neighbor aggregation concatenated with local features gives 16 inputs; shared 12-unit tanh nonlinear head learns utility. Local MLP has 8 inputs. Three seeds per variant, 300 full-batch updates, 768 retained computed labels per fit. Ensemble average determines greedy utility coverage. Same calibration and test endpoints as #345, no test labels used for selection. Static chosen subsets of 4/8 narrow tables; graph/model not needed in deployment. Graph is landmark-level, NOT full-map GNN. The two graph models have identical parameter counts; local model has fewer. Existing baselines copied from pinned #345 report; new methods independently checked against BFS. No new physical or independent-site evidence.

## MIT third floor

| Method | Table bytes | Mean expansions |
|---|---:|---:|
| full16 | 1513408 | 205.10 |
| fps4 | 378352 | 632.29 |
| random4 | 378352 | 904.76 |
| gap4 | 378352 | 568.75 |
| neural4 | 378352 | 596.27 |
| search4 | 378352 | 584.53 |
| fps8 | 756704 | 379.22 |
| random8 | 756704 | 336.25 |
| gap8 | 756704 | 430.58 |
| neural8 | 756704 | 379.22 |
| search8 | 756704 | 311.97 |
| local4 | 378352 | 615.21 |
| euclidean4 | 378352 | 561.14 |
| geodesic4 | 378352 | 498.39 |
| local8 | 756704 | 389.81 |
| euclidean8 | 756704 | 369.52 |
| geodesic8 | 756704 | 416.96 |

## Orebro

| Method | Table bytes | Mean expansions |
|---|---:|---:|
| full16 | 1985280 | 159.81 |
| fps4 | 496320 | 320.63 |
| random4 | 496320 | 380.64 |
| gap4 | 496320 | 234.95 |
| neural4 | 496320 | 234.95 |
| search4 | 496320 | 234.95 |
| fps8 | 992640 | 193.13 |
| random8 | 992640 | 211.41 |
| gap8 | 992640 | 174.41 |
| neural8 | 992640 | 195.66 |
| search8 | 992640 | 170.05 |
| local4 | 496320 | 234.95 |
| euclidean4 | 496320 | 234.95 |
| geodesic4 | 496320 | 234.95 |
| local8 | 992640 | 195.66 |
| euclidean8 | 992640 | 195.17 |
| geodesic8 | 992640 | 196.41 |

1152 new BFS/path checks. Graph self-test: {"graphRows":5,"permutationFeatureChecks":20}. Training and evaluation in isolated JS; native CLI/CI pending. Source connector IDs and lengths verified; native byte hashes not replayed. Prior study's raw rights and calibration limits remain. No claims of novelty, real-time speed, or AAC reproduction.

Replay: node experiments/eval_graph_landmark_budget.mjs intel.json csail.json mit.log orebro.log results/learned_landmark_selection_2026-12-13.json results/neural_memory_budget_2026-12-13.json ; self-test: node experiments/eval_graph_landmark_budget.mjs --self-test.
