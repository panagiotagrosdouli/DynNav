# Contribution 21 — PPO Navigation Agent and Policy Safety Evaluation

<!-- replicated-study:start -->
**Replicated simulation test: supported.** The three trained PPO policies succeed more often than shielded greedy control.

Goal reached without collision (higher is better): 0.956 against 0.918 for the baseline (greedy goal seeking with a safety shield); difference 0.038 [0.0107, 0.066], 95% CI, 500 paired units. [Protocol, limits and all results](../../research_experiments/replicated/README.md).
<!-- replicated-study:end -->

## Authentic recorded-data and ROS 2 evidence

- **Recorded source:** [Dingo offline trajectories; live Gazebo rollout](https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/).
- **Evaluation:** Offline supervised comparison and separate actual on-policy simulation PPO, not offline PPO.
- **Retained evidence:** [report](../../evidence/c20_c22_real_dingo_training_2026-12-14.json) · [replay workflow](../../.github/workflows/c20-c25-authentic-dingo.yml).
- **Open scientific gate:** Both prior live policies failed all three evaluation episodes; real offline RL/reward data needed.
- **Boundary:** Recorded-data replay and generated Gazebo observations are separate; neither is a new physical DynNav trial.

<!-- dynnav-research-video:start -->
### Dedicated ROS 2 / Gazebo recording

![C21 original simulation excerpt](robot/research_video.gif)

[Full MP4, metadata and experiment artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/52960551589/artifacts/18328153172) · [Video provenance](robot/research_video.json)

Scope: scoped experiment; exit 0 (execution only). Original simulation footage, not a physical robot or proof of efficacy.
<!-- dynnav-research-video:end -->

## Recorded Gazebo motion · C21

![C21 Gazebo](robot/rendered.gif)

### What was implemented and measured — Pioneer

| Stage | Evidence |
|---|---|
| Method | Train PPO on actual simulator transitions using wheel observations, bounded commands, nine 16-step updates and deterministic evaluation. |
| Execution and result | 144 on-policy transitions; 0/3 evaluation episodes within 8 cm; mean terminal error 0.306 m. |
| Limitations | Failed policy evaluation; no established improvement or deployment. |

**Files:** [implementation or weights](../../robots/ppo/C21.npz) · [measured report](../../robots/ppo/training.json) · [run 49315460241](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49315460241) · [SDF](robot/model.sdf) · [docs](docs/) · [experiments](experiments/) · [tests](tests/).

**Data and reproduction:** [evidence](../../docs/PHASE2_RESULTS.md). [Run the fleet](../../robots/README.md#run-one-or-more-robots) · [verify the recordings](../../scripts/rendered_fleet/extract_verified.py). The GIF contains five original frames from motion commissioning, not a video of the separate algorithm-specific mission. Full validation remains open.

Independent verification of all 5 original frames, SHA-256 digests and MCAP messages: [fleet verification report](../../robots/rendered_verification_49300308130.json). Rendering evidence does not certify a complete research mission or physical robot.

Five observed camera frames. Motion commissioning recorded scan × 27. The shared batch MCAP contains 4000 messages. This simulation checks motion and sensors only.

[Frame](robot/rendered.png) · [Trajectory](robot/rendered.csv) · [Metadata](robot/rendered.json) · [ROS bag](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49300308130/artifacts/16759992743)

## New executed authentic-data experiments — 2026-12-14

Actual offline supervised learning from historical Dingo commands, 3 seeds; not PPO on recorded data. Persistence baseline wins.

[Evidence 1](../../evidence/c20_c22_real_dingo_training_2026-12-14.json) · [C01–C26 evidence inventory](../../docs/studies/C01_C26_EXECUTED_AUTHENTIC_GAZEBO_2026-12-14.md).

## Pioneer — dedicated C21 research robot

![Pioneer robot design and intended function](robot/overview.svg)

**Intended mission:** Learn a navigation policy with PPO. Sensors: imu, lidar. Dedicated Gazebo model and ROS 2 topics `/model/c21/...`.

[Robot architecture, operation and limits](robot/README.md) · [SDF](robot/model.sdf) · [ROS 2/Gazebo runs and trajectory artifacts](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/research-robot-fleet.yml).

The image is a design schematic. Initial commissioning measures simulator motion and messages, not validation of the intended mission or a physical robot.

### Measured ROS 2 / Gazebo execution — 2026-12-14

![Measured Pioneer trajectory and speed](robot/measured_commissioning.svg)

**PASS — motion commissioning:** displacement 0.556 m, 101 world pose samples, 101 wheel odometry messages and 107 IMU messages. This is executed simulation, not physical robot data. The motion check does not establish contribution mission efficacy.

[Measured JSON](robot/measured_commissioning.json) · [Raw run artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965/artifacts/16754710237)

[Ελληνικά](README_GR.md)

## Authentic data — 2026-12-10 update

**Research objective:** Learn a navigation policy with real parameter updates.

**Evidence status:** Merged #282: 20 optimizer updates in synthetic environment, 0/16 held-out successes. Real training execution is not real-data learning. · [CI run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/48426733884)

**Next scientific gate:** Acquire real observation/action/reward trajectories; offline or commissioned physical RL with held-out episodes.

Offline observations do not establish physical robot execution. Synthetic studies remain historical/software controls, not authentic-data acceptance evidence. [Repository-wide plan](../../docs/AUTHENTIC_DATA_TRANSITION.md).

[![Module](https://img.shields.io/badge/Module-21-purple)](.) [![Type](https://img.shields.io/badge/Type-Reinforcement%20Learning-blue)](.) [![Status](https://img.shields.io/badge/Status-Core%20Upgraded-brightgreen)](.)

## Plain-language summary

A reinforcement-learning navigation policy should not be judged only by training reward.

It should be evaluated by whether it:

```text
reaches the goal,
avoids collisions,
keeps reasonable distance from obstacles,
benefits from a safety shield,
and outperforms simple baselines.
```

Contribution 21 implements a PPO-style navigation agent with risk-shaped rewards. The upgraded version adds policy safety evaluation against a greedy baseline and a shielded PPO variant.

---

## Research Question

> **RQ21:** Can PPO-style reinforcement learning produce navigation policies that are effective and safe under risk-shaped rewards and runtime shielding?

This contribution studies:

- PPO-style actor-critic navigation,
- risk-shaped rewards,
- Generalized Advantage Estimation,
- rollout-based policy evaluation,
- shielded learned policies,
- safety and success metrics.

---

## Reward Structure

```text
r = r_progress - λ_risk · r_risk - λ_collision · r_collision + r_goal
```

| Component | Value / Meaning |
|---|---|
| Step penalty | small cost per step |
| Progress reward | reward for reducing goal distance |
| Obstacle penalty | penalty when obstacle distance becomes small |
| Collision penalty | strong penalty for unsafe contact |
| Goal reward | reward for reaching the goal |

---

## Existing Components

The original C21 implementation includes:

- `PPOConfig`,
- `ActorNetwork`,
- `CriticNetwork`,
- `RolloutBuffer`,
- `NavEnv`,
- `PPOAgent`,
- rollout collection,
- GAE computation,
- PPO-style loss logging.

---

## New Upgrade Added

C21 now includes:

```text
ppo_policy_evaluator.py
```

This evaluator compares:

- PPO actor,
- shielded PPO actor,
- greedy goal-directed baseline.

It reports:

- success rate,
- collision rate,
- mean reward,
- mean episode length,
- mean minimum obstacle distance,
- mean final goal distance,
- shield intervention rate.

---

## Files

```text
21_ppo_navigation_agent/
├── README.md
├── ppo_nav_agent.py
├── ppo_policy_evaluator.py
├── docs/
│   └── SCIENTIFIC_UPGRADE.md
├── experiments/
│   └── eval_policy_safety.py
└── results/
    └── c21_policy_safety.csv
```

---

## Quick Start

Train the PPO skeleton:

```python
from contributions.21_ppo_navigation_agent.ppo_nav_agent import PPOAgent, PPOConfig, NavEnv

cfg = PPOConfig(obs_dim=14, hidden_dim=128, rollout_len=512)
agent = PPOAgent(cfg)
env = NavEnv(cfg)

training_log = agent.train(env, n_updates=100)
print(f"Final reward: {training_log[-1]['mean_ep_reward']:.2f}")
```

Run the new policy-safety benchmark:

```bash
python contributions/21_ppo_navigation_agent/experiments/eval_policy_safety.py
```

This generates:

```text
contributions/21_ppo_navigation_agent/results/c21_policy_safety.csv
```

---

## Policy Evaluation Metrics

| Metric | Meaning |
|---|---|
| Success rate | Fraction of episodes reaching the goal |
| Collision rate | Fraction of episodes entering collision distance |
| Mean reward | Average episode reward |
| Mean episode length | Average number of executed steps |
| Mean minimum obstacle distance | Average closest approach to obstacles |
| Final goal distance | Remaining distance to the goal at episode end |
| Shield intervention rate | Fraction of steps where the safety wrapper modifies action |

---

## Scientific Contribution

The upgraded C21 contribution is not simply:

> Implement a PPO training loop.

It is stronger:

> Evaluate learned and baseline navigation policies using safety-relevant outcomes and quantify the effect of runtime shielding.

This makes the RL contribution experimentally auditable.

---

## Integration

- **Uses:** C12 diffusion risk maps for future risk-shaped rewards
- **Wrapped by:** C18 formal safety shields during deployment
- **Extended by:** C22 curriculum RL for staged training
- **Can be screened by:** C13 latent world-model imagined rollouts
- **Can trigger:** C05 safe mode when policy confidence or safety margins degrade

Recommended runtime interface:

```text
policy_input = {
    observation,
    local_risk_map,
    goal_direction,
    shield_state,
    safety_margin
}
```

---

## Limitations

- The PPO update uses CPU PyTorch autograd with a small NumPy-backed network; it is not a production RL stack.
- The environment is synthetic and low-dimensional.
- The shielded benchmark uses a lightweight correction rule, not a certified CBF/QP solver.
- ROS 2 integration, real-data training, vectorized training, and safety validation remain unverified.

---

## Next Research Step

The strongest extension is shielded PPO training:

```text
policy action
      ↓
formal shield
      ↓
safe executed action
      ↓
PPO update from shielded experience
```

This would align training-time and deployment-time safety constraints.

---

## Conclusion

Contribution 21 establishes the reinforcement-learning navigation layer of DynNav.

The upgraded version makes it stronger by adding policy-safety evaluation and baseline comparison rather than relying only on training reward.

## Actual CPU policy update (integration revision)

`PPOAgent.update` now differentiates the clipped Gaussian PPO surrogate, value
MSE and entropy objective using CPU PyTorch, applies globally clipped SGD steps,
and writes learned parameters back to the NumPy inference networks. Rollout
truncations bootstrap the critic; terminal episodes do not. `NavEnv(seed=...)`
permits repeatable toy training. Install CPU PyTorch to use the update path.

```bash
python contributions/21_ppo_navigation_agent/experiments/train_ppo_cpu.py \
  --updates 20 --eval-seeds 16 --output work/c21_training
```

This retains optimizer losses, an actual NPZ checkpoint, seed/config/source
hashes, and paired held-out outcomes against initial and greedy policies. When a
rollout contains no completed episode, completed-episode means are recorded as
null and the partial-rollout reward and length are stored separately; a missing
episode is not encoded as zero reward. It does not replace the historical
negative smoke results. Actual parameter learning is not evidence of navigation
superiority, arbitrary-map generalization or ROS/robot closed-loop validation.
The environment is the retained toy simulator, not Gazebo.

[C21 experimental scope and outstanding checks](../../docs/RESEARCH_PROGRESS_MATRIX.md#c21)

[Experimental results and limitations](../../docs/PHASE2_RESULTS.md)

## Real logged control candidate

[FrodoBots-Mini-4K](https://huggingface.co/datasets/BitRobot/FrodoBots-Mini-4K) provides actual commands and wheel RPM; [new three-ride original control evaluation](../../.github/workflows/frodobots-logged-controls.yml) pending. No source reward or offline RL training claim. [Logged reward and episode intake](../../docs/INDEPENDENT_REAL_WORLD_GAP_PROGRAMME.md) explicitly rejects relabelled rewards under its source-reward protocol.

### Verified original independent data result

FrodoBots-Mini-4K: three physical teleoperated rides, 11,716 evaluated transitions, robot/country-disjoint. Command-conditioned wheel RPM RMSE vs persistence: Vietnam 3.577/3.803, China 6.022/7.055, Philippines 8.436/7.970 (worse). No logged reward or offline RL training. [Original artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49662933641/artifacts/16937504934).

[Retained result hashes and metrics](../../evidence/independent_real_data_verified_2026-12-16.json). Physical DynNav trials: zero.

## Trained policy (30 December 2026)

Earlier results used an untrained network or 20 SGD updates. The original goal reward also paid for standing near the goal. The policy is now trained for 307,200 steps with Adam, a reward for distance gained, and termination on collision. The previous behaviour remains the default configuration.

500 held-out episodes, paired across policies:

| Policy | Success | Collision | Timeout |
|---|---:|---:|---:|
| Greedy | 0.368 | 0.632 | 0.000 |
| Greedy + shield | 0.900 | 0.050 | 0.050 |
| PPO, seed 0 / 1 / 2 | 0.950 / 0.938 / 0.952 | 0.024 / 0.026 / 0.018 | 0.026 / 0.036 / 0.030 |
| PPO + shield, seed 0 / 1 / 2 | 0.962 / 0.944 / 0.954 | 0.000 / 0.002 / 0.002 | 0.038 / 0.054 / 0.044 |

The clear gain is over plain greedy; over shielded greedy it is 4 to 6 points. This is a synthetic point robot with static obstacles, not the "highly dynamic" setting of the research question, and no classical A* baseline was run.

```bash
python contributions/21_ppo_navigation_agent/experiments/train_ppo_policy.py --out-dir /tmp/c21
```

---

## Navigation

- [DynNav project root](../../README.md)
- [Parent directory guide](../README.md)
