# Contribution 22 — Curriculum RL Training and Strategy Evaluation

<!-- replicated-study:start -->
**Replicated simulation test: not shown.** Adaptive curriculum reaches the goal in fewer steps after an equal 10240-step training budget.

Steps to goal on the hardest stage (lower is better): 132 against 116 for the baseline (PPO trained only on the hardest stage); difference 15.8 [-2.35, 33.6], 95% CI, 40 paired units. [Protocol, limits and all results](../../research_experiments/replicated/README.md).
<!-- replicated-study:end -->

**Follow-up on unused seeds: supported when only arrival is rewarded.** With equal training the curriculum reaches the goal in 78 steps against 191 without it (40 of 40 pairs better), and in 100% of episodes against 57%. With payment for every step towards the goal, as tested above, the curriculum does not help. [Method and limits](../../research_experiments/followup/README.md).

## Authentic recorded-data and ROS 2 evidence

- **Recorded source:** [Dingo offline trajectories; curriculum rollout](https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/).
- **Evaluation:** Matched-budget supervised curriculum and separate on-policy simulation scheduling.
- **Retained evidence:** [report](../../evidence/c20_c22_real_dingo_training_2026-12-14.json) · [replay workflow](../../.github/workflows/c20-c25-authentic-dingo.yml).
- **Open scientific gate:** No measured advantage; independent difficulty labels and resets needed.
- **Boundary:** Recorded-data replay and generated Gazebo observations are separate; neither is a new physical DynNav trial.

<!-- dynnav-research-video:start -->
### Dedicated ROS 2 / Gazebo recording

![C22 original simulation excerpt](robot/research_video.gif)

[Full MP4, metadata and experiment artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/52960551589/artifacts/18329761126) · [Video provenance](robot/research_video.json)

Scope: scoped experiment; exit 0 (execution only). Original simulation footage, not a physical robot or proof of efficacy.
<!-- dynnav-research-video:end -->

## Recorded Gazebo motion · C22

![C22 Gazebo](robot/rendered.gif)

### What was implemented and measured — Mentor

| Stage | Evidence |
|---|---|
| Method | Train PPO with a scheduled relative target radius, using the same bounded simulator protocol and independent world-pose evaluation. |
| Execution and result | 144 on-policy transitions; 0/3 evaluation episodes within 8 cm; mean terminal error 0.376 m. |
| Limitations | One seed and shared simulator state; no demonstrated curriculum advantage. |

**Files:** [implementation or weights](../../robots/ppo/C22.npz) · [measured report](../../robots/ppo/training.json) · [run 49315460241](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49315460241) · [SDF](robot/model.sdf) · [docs](docs/) · [experiments](experiments/) · [tests](tests/).

**Data and reproduction:** [c20_c22_real_dingo_training_2026-12-14.json](../../evidence/c20_c22_real_dingo_training_2026-12-14.json). [Run the fleet](../../robots/README.md#run-one-or-more-robots) · [verify the recordings](../../scripts/rendered_fleet/extract_verified.py). The GIF contains five original frames from motion commissioning, not a video of the separate algorithm-specific mission. Full validation remains open.

Independent verification of all 5 original frames, SHA-256 digests and MCAP messages: [fleet verification report](../../robots/rendered_verification_49300308130.json). Rendering evidence does not certify a complete research mission or physical robot.

Five observed camera frames. Motion commissioning recorded scan × 27. The shared batch MCAP contains 4000 messages. This simulation checks motion and sensors only.

[Frame](robot/rendered.png) · [Trajectory](robot/rendered.csv) · [Metadata](robot/rendered.json) · [ROS bag](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49300308130/artifacts/16759992743)

## New executed authentic-data experiments — 2026-12-14

Matched 480 gradient updates per model, 3 seeds, uniform vs curriculum. Curriculum did not outperform uniform; this is supervised command prediction.

[Evidence 1](../../evidence/c20_c22_real_dingo_training_2026-12-14.json) · [C01–C26 evidence inventory](../../docs/studies/C01_C26_EXECUTED_AUTHENTIC_GAZEBO_2026-12-14.md).

## Mentor — dedicated C22 research robot

![Mentor robot design and intended function](robot/overview.svg)

**Intended mission:** Learn over progressively harder worlds. Sensors: imu, lidar. Dedicated Gazebo model and ROS 2 topics `/model/c22/...`.

[Robot architecture, operation and limits](robot/README.md) · [SDF](robot/model.sdf) · [ROS 2/Gazebo runs and trajectory artifacts](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/research-robot-fleet.yml).

The image is a design schematic. Initial commissioning measures simulator motion and messages, not validation of the intended mission or a physical robot.

### Measured ROS 2 / Gazebo execution — 2026-12-14

![Measured Mentor trajectory and speed](robot/measured_commissioning.svg)

**PASS — motion commissioning:** displacement 0.598 m, 101 world pose samples, 101 wheel odometry messages and 108 IMU messages. This is executed simulation, not physical robot data. The motion check does not establish contribution mission efficacy.

[Measured JSON](robot/measured_commissioning.json) · [Raw run artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965/artifacts/16754710237)

[Ελληνικά](README_GR.md)

## Authentic data — 2026-12-10 update

**Research objective:** Compare adaptive and fixed curricula at matched budgets.

**Evidence status:** Merged #282: 24,576 synthetic environment steps, 0/48 held-out successes; no curriculum advantage. · [CI run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/48426733884)

**Next scientific gate:** Acquire real trajectories and task difficulty labels; compare matched training budgets and disjoint recordings.

Offline observations do not establish physical robot execution. Synthetic studies remain historical/software controls, not authentic-data acceptance evidence. [Repository-wide plan](../../docs/AUTHENTIC_DATA_TRANSITION.md).

[![Module](https://img.shields.io/badge/Module-22-purple)](.) [![Type](https://img.shields.io/badge/Type-Reinforcement%20Learning-blue)](.) [![Status](https://img.shields.io/badge/Status-Core%20Upgraded-brightgreen)](.)

## Plain-language summary

Training a navigation policy directly in a very hard environment can fail.

Curriculum learning starts with easier tasks and gradually increases difficulty:

```text
easy → medium → hard → expert → extreme
```

Contribution 22 connects adaptive difficulty scheduling to C21 PPO updates. Its actual comparison trains adaptive curriculum and fixed-target PPO policies with matched environment-step budgets. A separate synthetic scheduler proxy remains, and its values are not actual policy-training results.

The key idea is:

> A curriculum should be judged by how efficiently and stably it moves the agent toward harder tasks, not only by whether it produces a training log.

---

## Research Question

> **RQ22:** Does curriculum training reduce sample complexity and improve generalization to unseen navigation environments?

This contribution studies:

- adaptive curriculum scheduling,
- fixed curriculum scheduling,
- reverse curriculum concepts,
- stage progression,
- success-rate trends,
- training stability,
- held-out transfer,
- sample-efficiency proxies.

---

## Difficulty Dimensions

| Stage | Obstacles | Map Size | Obstacle Speed | Sensor Noise |
|---|---:|---:|---:|---:|
| easy | 2 | 5×5 m | static | 0.00 |
| medium | 5 | 8×8 m | static | 0.05 |
| hard | 10 | 10×10 m | 0.1 m/s | 0.10 |
| expert | 18 | 15×15 m | 0.3 m/s | 0.20 |
| extreme | 25 | 20×20 m | 0.5 m/s | 0.30 |

---

## Existing Components

The original C22 implementation includes:

- `DifficultyLevel`,
- `CURRICULUM_STAGES`,
- `CurriculumStrategy`,
- `CurriculumScheduler`,
- `CurriculumNavEnv`,
- `run_curriculum_training`.

---

## Actual PPO Comparison

Run the matched-step training comparison:

```bash
python contributions/22_curriculum_rl/experiments/compare_actual_ppo.py --step-budget 4096 --training-seeds 41 42 43 --eval-seeds 1000 1001 1002 1003 1004 1005 1006 1007 --output results/c22_matched_actual_ppo
```

Each strategy receives the same environment-step budget and training seeds. Evaluation uses disjoint environment seeds at the hardest registered synthetic stage. The run retains checkpoints, per-episode logs, held-out rows, source hashes and configurations. It is exploratory and does not presume curriculum benefit.

## Synthetic Scheduler Proxy

`curriculum_evaluator.py` uses hand-specified success probabilities. It is not PPO training or learned-policy evidence. Its progression, stability and transfer fields are synthetic proxy metrics.

- final stage reached,
- number of stage transitions,
- episodes needed to reach hard stage,
- mean success in final window,
- success trend,
- stability score,
- held-out transfer success,
- sample-efficiency score.

---

## Files

```text
22_curriculum_rl/
├── README.md
├── curriculum_rl.py
├── curriculum_evaluator.py
├── docs/
│   └── SCIENTIFIC_UPGRADE.md
├── experiments/
│   ├── compare_actual_ppo.py
│   └── eval_curriculum_strategies.py  # synthetic scheduler proxy
└── results/
    └── c22_curriculum_strategies.csv
```

---

## Quick Start

Run an actual matched-budget CPU PPO comparison:

```bash
python contributions/22_curriculum_rl/experiments/compare_actual_ppo.py \
  --step-budget 4096 --training-seeds 41 42 43 \
  --eval-seeds 1000 1001 1002 1003 1004 1005 1006 1007 \
  --output results/c22_matched_actual_ppo
```

Run the separate synthetic scheduler proxy:

```bash
python contributions/22_curriculum_rl/experiments/eval_curriculum_strategies.py
```

This generates:

```text
contributions/22_curriculum_rl/results/c22_curriculum_strategies.csv
```

---

## Curriculum Strategies

| Strategy | Meaning |
|---|---|
| `adaptive` | Advance when rolling success rate crosses the stage threshold |
| `fixed` | Advance after a fixed number of episodes |
| `reverse` | Trains in the final world from the start; the goal moves further away as the robot succeeds. Tested in code, not yet compared in a study |

---

## Synthetic Proxy Metrics

| Metric | Meaning |
|---|---|
| Final stage | Highest curriculum stage reached by the end |
| Stage transitions | Number of difficulty increases |
| Episodes to hard | How many episodes were needed to reach hard difficulty |
| Final-window success | Mean success rate in the last evaluation window |
| Success trend | Final-window success minus early-window success |
| Stability score | Penalizes unstable or excessive stage switching |
| Held-out transfer success | Simulated success on unseen difficulty setting |
| Sample-efficiency score | Stage-progress and success normalized by episode budget |

---

## Scientific Contribution

The upgraded C22 contribution is not simply:

> Schedule RL training difficulty.

It is stronger:

> Evaluate curriculum strategies using progression, stability, sample-efficiency, and held-out transfer metrics.

This makes curriculum learning auditable and comparable.

---

## Integration

- **Wraps:** C21 PPO navigation agent environment
- **Uses:** C18 safety shields for safe policy execution during training
- **Can use:** C12 diffusion risk maps for progressively harder risk fields
- **Can extend:** C16 federated learning for fleet-wide curriculum adaptation
- **Can trigger:** C05 safe mode when difficulty rises faster than safety competence

Recommended runtime interface:

```text
curriculum_state = {
    current_stage,
    rolling_success_rate,
    rolling_violation_rate,
    shield_intervention_rate,
    next_stage_candidate
}
```

---

## Limitations

- Training and evaluation use a synthetic point-navigation environment, not ROS, Gazebo, or a physical robot.
- The initial matched-step run uses small budgets and three training seeds; it is exploratory, not confirmatory.
- Held-out seeds use the same environment generator and target stage.
- The synthetic scheduler proxy is not policy learning.
- Reverse curriculum is unsupported until a goal-expansion start-state generator is implemented.

---

## Next Research Step

The strongest extension is safety-aware curriculum adaptation:

```text
success rate + violation rate + shield interventions
      ↓
advance, hold, or reduce difficulty
```

This would ensure the agent progresses only when it is both successful and safe.

---

## Conclusion

Contribution 22 establishes the curriculum-learning layer of DynNav.

The upgraded version makes the module stronger by comparing curriculum strategies through measurable progression, stability, and transfer metrics.

## Actual curriculum learning path

`run_curriculum_training` now collects actions from C21's policy and applies real
PPO gradient updates after each episode. Environment and policy sampling are
seeded, loss values and parameter-update norms are retained, and the episode's
starting stage is recorded before any scheduler transition. Time-limit endings
bootstrap the critic; goal success is terminal. CPU PyTorch is required, with no
silent random-policy fallback.

The original synthetic strategy-evaluator artifacts remain separate and are not
upgraded into learned-policy evidence. No curriculum benefit is established by
the update regression tests. The `REVERSE` strategy
keeps the final world and moves the goal away step by step; no study compares it yet.

[C22 experimental scope and outstanding checks](../../docs/RESEARCH_PROGRESS_MATRIX.md#c22)

[Experimental results and limitations](../../docs/PHASE2_RESULTS.md)

## Real logged control candidate

[FrodoBots-Mini-4K](https://huggingface.co/datasets/BitRobot/FrodoBots-Mini-4K) and [new robot-disjoint command/response evaluation](../../.github/workflows/frodobots-logged-controls.yml) pending. No source-logged reward or curriculum advantage claim. [Episode and independent site intake](../../docs/INDEPENDENT_REAL_WORLD_GAP_PROGRAMME.md) defines the next gate.

### Verified original independent data result

FrodoBots-Mini-4K: three physical teleoperated rides, 11,716 evaluated transitions, robot/country-disjoint. Command-conditioned wheel RPM RMSE vs persistence: Vietnam 3.577/3.803, China 6.022/7.055, Philippines 8.436/7.970 (worse). No logged reward or offline RL training. [Original artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49662933641/artifacts/16937504934).

[Retained result hashes and metrics](../../evidence/independent_real_data_verified_2026-12-16.json). Physical DynNav trials: zero.

### Repeated matched-arm failures and guard instrumentation

[Curriculum attempt](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49661401285/artifacts/16941477653) and [fixed-target attempt](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49661401285/artifacts/16941838051) each completed eight training steps and one optimizer block, then failed the combined feedback/command-route/clearance guard before evaluation. [Verified source report hashes and retained outcomes](../../evidence/c22_feedback_guard_repeat_2026-12-16.json). First-block goals differ, so returns cannot establish curriculum advantage. The shared C21/C22 adapter now reports exact failed guard predicates, timestamps, receipt ages, command graph counts, clearance, block/step/phase and optimizer duration. Existing 2 s freshness, 350 ms skew, exclusive command route, clearance and travel gates remain unchanged. No native rerun or physical policy validation is claimed yet.

### Exact feedback failure observed before refresh correction

The instrumented [curriculum](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49733326562/artifacts/16973821575) and [fixed-target](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49733326562/artifacts/16973762916) reports both identify stamp skew as the sole failed guard predicate, at block 1 step 0: 876 ms and 888 ms versus the unchanged 350 ms limit. All other predicates passed. Both completed eight training steps and one block, no evaluation. The stopped-feedback refresh already merged in #502 is a candidate correction; native rerun remains pending. No causal proof or curriculum advantage.

---

## Navigation

- [DynNav project root](../../README.md)
- [Parent directory guide](../README.md)
