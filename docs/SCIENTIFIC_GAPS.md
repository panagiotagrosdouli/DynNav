# Measured effects and limitations

![Offline comparisons](../experiments/recorded_pilots/results.svg)

## Atlas

Does a neural secondary priority reduce expansions at fixed optimal cost? Across 36 generated queries on one recorded office map, every method agreed with Dijkstra. Results below include search and path extraction, excluding training and ALT preprocessing. Maximum queue length measures entries, not total memory.

| Method | Mean expanded | Median ms | Max queue |
|---|---:|---:|---:|
| Dijkstra | 1557.33 | 2.590 | 82 |
| Manhattan A* | 327.53 | 0.331 | 571 |
| Four-landmark ALT | 161.75 | 0.589 | 541 |
| Neural tie | 330.28 | 7.506 | 578 |

The neural tie added 2.75 expansions on average. Scalar Python inference was costly. ALT reduced expansions most. All methods use unit costs. Manhattan remains the primary admissible heuristic for the neural method. No claim about unseen sites, finite robot clearance or controller performance follows.

## Clarity

Can wrench features beat training-majority classification? Across 15 overlapping task/seed splits the classifier got 344 of 467 test appearances correct versus 195 for majority. At probability ≥0.8 it retained 153 and got 129 correct. On LP5 it got only 11 of 25 retained predictions correct. Confidence alone is insufficient for deployment.

Identical feature vectors were grouped before splitting. LP2 and LP3 each have 44 unique vectors among 47 episodes. LP4 has 116/117 and LP5 has 160/164. Earlier episode-only splits warrant a leakage audit. The largest positive-direction term for the predicted class versus runner-up describes a model contrast. The full signed sum plus intercept reconstructs the log odds. This does not establish causal attribution, linguistic correctness or multimodal grounding.

Scores are descriptive. Resampled episodes and queries from one map do not supply independent site trials for population confidence intervals.
