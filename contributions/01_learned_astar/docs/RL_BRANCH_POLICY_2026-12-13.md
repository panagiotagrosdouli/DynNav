# Reinforcement learning for certified branch ordering (2026-12-13)

Synthetic exploratory policy-gradient study. The optional branchChoice callback selects which of two feasible sibling subtrees is visited first, with the other pushed onto the stack. It receives frozen snapshots of the branch states and incumbent. Neither action prunes a subtree. The certified selector, tie rule, bounds, and expansion limits remain unchanged. The callback and branchPriority are mutually exclusive. Invalid action values are rejected.

## Learning protocol

The episodic environment is the full deterministic certified search on a training grid and fixed query set. At each binary split, the stochastic Bernoulli policy chooses which child is visited first. The logit is a linear function of 12 clipped differences of branch state features and a bias (13 coefficients). Features include exact lower bounds, selected/remaining cardinalities, minimum mask, gap and singleton summaries, and incumbent-relative lower bounds. This is a linear policy-gradient model, not a deep neural network, GNN or supervised learning. Actions receive a terminal reward derived from actual executed search, not exhaustive labels:

R = -log(C_policy/C_index), C = A* expansions + 0.1 * tree visits + 0.05 * binary decisions.

The constants are chosen proxy weights, not measured time, inference FLOPs or energy. Other policies' scoring costs are not fully represented by this proxy; A* expansions, calls and branch visits are the primary matched metrics. The training algorithm is episodic REINFORCE with a fixed per-map index reference, batch averaged score-function gradient, gradient norm clipping and bounded coefficients. The initial bias favors inclusion. Three fixed seeds, 16 epochs, 16 generated training grids; average final coefficients, then freeze and use deterministic threshold at 0.5. No test tuning, no exhaustive training labels. Training uses the same generator as the prior adaptive pilot but disjoint seeds. Evaluation uses 12 new generator seeds and compares index, minimum mask, lower bound, greedy completion, one fixed-seed random policy and frozen RL. All have identical tie pruning. Full exhaustive evaluation is only the test audit. Three detour-enriched calibration queries per map; not representative of a random robot workload.

## Evidence

Training episodes: 768, binary decisions: 23224. Exact winner checks: 72; budget checks: 144. Full synthetic 16-landmark cases include all 1,820 and 12,870 feasible subsets.

| Policy | A* expansions | Calls | Tree visits | Best/tied maps |
|---|---:|---:|---:|---:|
| index | 17977 | 991 | 1784 | 10/12 |
| min_mask | 17977 | 991 | 1784 | 10/12 |
| lower_bound | 17984 | 991 | 1784 | 10/12 |
| greedy_completion | 17901 | 986 | 1784 | 10/12 |
| random | 21981 | 1191 | 2054 | 2/12 |
| rl_frozen | 17977 | 991 | 1784 | 10/12 |

Exhaustive work 1153504, calls 48984. Full result includes training history, weights, seeds, per-map runs, partial budgets and incumbent-conditioned regret. All exact runs recover the same lexicographic winner. No measured latency, inference time, RSS, independent LiDAR or physical trials. A deterministic smoke study repeated twice in isolated JS; native CLI and GitHub CI not verified.

## Reproduction
```sh
node contributions/01_learned_astar/experiments/eval_rl_branch_policy.mjs
node contributions/01_learned_astar/tests/test_rl_branch_policy.mjs
```
