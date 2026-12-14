# C22 Scientific Upgrade Notes — Curriculum Strategy Evaluation

## What was already strong

Contribution 22 already introduced a useful reinforcement-learning training idea:

> Start the navigation agent in easy environments and progressively increase task difficulty as competence improves.

The existing module includes:

- difficulty levels,
- adaptive curriculum scheduler,
- fixed schedule option,
- reverse curriculum option,
- curriculum-aware navigation environment,
- training log generation.

This is important because direct RL training on difficult navigation tasks can be sample-inefficient and unstable.

## Main weakness before this upgrade

The original module described curriculum scheduling, but did not evaluate the curriculum itself.

A reviewer could ask:

> Does the curriculum actually progress through difficulty stages?

or:

> Which strategy is better: adaptive, fixed, or reverse?

or:

> Does the learned competence transfer to a held-out difficulty setting?

## New contribution added

C22 now includes:

```text
curriculum_evaluator.py
experiments/eval_curriculum_strategies.py
```

The synthetic scheduler proxy compares adaptive and fixed schedules using hand-specified success probabilities. It is not a learned-policy experiment. Reverse curriculum is not included because its goal-expansion semantics are not implemented.

A separate actual-PPO script now compares adaptive curriculum with a fixed hardest-stage baseline under identical environment-step budgets. It runs on CPU, retains checkpoints and episode logs, and evaluates on disjoint environment seeds. The initial workflow uses three training seeds, 4,096 environment steps per condition, and eight held-out seeds per policy.

It reports:

- final stage reached,
- number of stage transitions,
- episodes needed to reach hard stage,
- mean success in the final window,
- success trend,
- stability score,
- held-out transfer success,
- sample-efficiency score.

## New benchmark

Run the synthetic scheduler proxy:

```bash
python contributions/22_curriculum_rl/experiments/eval_curriculum_strategies.py
```

Run actual matched-budget PPO training:

```bash
python contributions/22_curriculum_rl/experiments/compare_actual_ppo.py --step-budget 4096 --training-seeds 41 42 43 --eval-seeds 1000 1001 1002 1003 1004 1005 1006 1007 --output results/c22_matched_actual_ppo
```

Output of the proxy:

```text
contributions/22_curriculum_rl/results/c22_curriculum_strategies.csv
```

## Reviewer-safe claim

A stronger claim after this upgrade is:

> Contribution 22 evaluates curriculum RL strategies using progression, stability, sample-efficiency, and held-out transfer metrics, rather than only logging curriculum episodes.

## Relationship to other contributions

C22 connects directly to:

- C21 PPO navigation agent as the underlying policy learner,
- C18 safety shields for safe policy execution during training,
- C12 diffusion risk maps for progressively harder risk shaping,
- C16 federated learning for fleet-wide policy adaptation.

## Limitations

- The scheduler proxy uses a hand-specified learning-curve simulator; its values are not PPO results.
- The actual PPO comparison remains a small synthetic 2D environment, not ROS, Gazebo, or physical execution.
- The initial matched-step run is exploratory and cannot establish generalization or a curriculum advantage.
- Reverse curriculum remains unsupported until a real goal-expansion start-state generator exists.

## Next research step

The strongest extension is safety-aware curriculum adaptation:

```text
success rate + violation rate + shield interventions -> next difficulty stage
```

This would connect C22 directly to C18 and ensure that advancement requires both performance and safety.
