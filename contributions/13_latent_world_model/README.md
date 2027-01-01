<h1 align="center">Orion · C13</h1>
<p align="center"><strong>Latent World Models and Rollout Audit</strong></p>
<p align="center">DynNav · Panagiota Grosdouli</p>
<p align="center"><a href="README_GR.md">Ελληνικά</a> · <a href="robot/README.md">Orion</a> · <a href="RESEARCH_DOSSIER_EN.md">Research dossier</a></p>

<!-- dynnav-research-video:start -->
### Dedicated ROS 2 / Gazebo recording

![C13 original simulation excerpt](robot/research_video.gif)

[Full MP4, metadata and experiment artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/52960551589/artifacts/18328114882) · [Video provenance](robot/research_video.json)

Scope: scoped experiment; exit 0 (execution only). Original simulation footage, not a physical robot or proof of efficacy.
<!-- dynnav-research-video:end -->

<!-- replicated-study:start -->
**Replicated simulation test: supported.** A motion model fitted to the robot's logs predicts better than ideal kinematics.

Position error after 4 s (lower is better): 0.023 against 0.162 for the baseline (kinematic rollout); difference -0.139 [-0.148, -0.131], 95% CI, 300 paired units. [Protocol, limits and all results](../../research_experiments/replicated/README.md).
<!-- replicated-study:end -->

## Authentic recorded-data and ROS 2 evidence

- **Recorded source:** [LILocBench](https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/) and [MR.CLAM](https://asrl.utias.utoronto.ca/datasets/mrclam/).
- **Evaluation:** Deterministic 8-state tanh transition on a shared short profile; persistence speed MSE 0.000579 vs learned 0.000120 (79.27% reduction); 87 modified nonzero commands.
- **Retained evidence:** [MR.CLAM rollout report](../../evidence/c13_mrclam_cross_robot_rollout_2026-12-10.json) · [transition code](../../scripts/research_missions/train_transition.py).
- **Open scientific gate:** Independent longer-horizon stochastic world-model validation missing.
- **Boundary:** A shared short profile does not establish long-horizon generalization.

## Recorded Gazebo motion · C13

### What was implemented and measured — Orion

| Stage | Evidence |
|---|---|
| Method | Deterministic RSSM: z_{t+1} = f_θ(z_t, a_t); 8-state tanh transition trained on command-motion pairs |
| Execution and result | Persistence speed MSE 0.000579 → learned 0.000120 (79.27% relative reduction); 87 nonzero commands modified |
| Limitations | Shared short profile; not stochastic RSSM or long-horizon rollout |

**Files:** [latent_world_model.py](latent_world_model.py) · [rollout_auditor.py](rollout_auditor.py) · [experiments](experiments/) · [tests](tests/).

**Data and reproduction:** [c13_mrclam_cross_robot_rollout_2026-12-10.json](../../evidence/c13_mrclam_cross_robot_rollout_2026-12-10.json).

## Orion — dedicated C13 research robot

![Orion robot design and intended function](robot/overview.svg)

**Intended mission:** Learn a latent world model and perform imagined mental rollouts before committing to real actions.

| Engineering schematic | Measured simulated motion |
|:---:|:---:|
| ![Orion](robot/overview.svg) | ![Trajectory](robot/measured_commissioning.svg) |

[Robot architecture, operation and limits](robot/README.md) · [Fleet guide](../../robots/README.md).

[Ελληνικά](README_GR.md)

## Plain-language summary

A reactive planner decides its next action based only on the current observation. A world model–based planner can simulate many hypothetical futures in its own "imagination" before choosing which action to execute.

Contribution 13 implements a Recurrent State Space Model (RSSM) inspired by DreamerV3. The RSSM maintains a compact latent representation (h_t, z_t) of the environment and learns to predict how the state changes under different actions. At planning time, the robot performs N imagined rollouts of horizon H in latent space, evaluating which trajectory minimizes risk and maximizes recoverability before executing any real action.

The critical connection to DynNav's core research is through Contribution 04: the rollout auditor evaluates whether imagined trajectories remain recoverable, penalising actions that lead to irreversible latent states even before they are executed in the real world.

---

## Research Question

> **RQ13:** Do latent-space mental rollouts reduce the frequency of irreversible navigation failures compared with reactive replanning alone?

This contribution studies:

- Recurrent State Space Model (RSSM) architecture,
- deterministic (h_t) and stochastic (z_t) latent paths,
- action-conditioned dynamics prediction,
- imagined trajectory generation,
- rollout-based risk evaluation,
- irreversibility penalty in imagination,
- rollout audit: comparing imagined vs executed trajectories.

---

## Conceptual Pipeline

```text
observation o_t + action a_t
        ↓
RSSM posterior: z_t ~ q(z | h_t, o_t)
        ↓
latent state (h_t, z_t)
        ↓
N imagined rollouts of horizon H:
  for each rollout:
    h_{t+k} = f(h_{t+k-1}, z_{t+k-1}, a_cand_{k})
    z_{t+k} ~ p(z | h_{t+k})
    r_hat = g(h_{t+k}, z_{t+k})
    irreversibility_penalty if no return path found
        ↓
select action with highest imagined return
        ↓
execute real action
        ↓
RolloutAuditor: compare imagined vs actual trajectory
```

---

## Existing Components

| Class / Function | File | Purpose |
|---|---|---|
| `RSSMConfig` | `latent_world_model.py` | Model dimensions: obs_dim, action_dim, latent_dim, hidden_dim, horizon, n_rollouts |
| `RSSM` | `latent_world_model.py` | Full RSSM: posterior, prior, reward predictor, imagine() method |
| `ImaginaryRollout` | `latent_world_model.py` | Single imagined trajectory: actions, latent states, rewards, irreversibility flags |
| `WorldModelPlanner` | `latent_world_model.py` | Selects best real action via imagined rollout scoring |
| `RolloutAuditor` | `rollout_auditor.py` | Compares imagined vs executed trajectories; computes prediction error |

---

## Files

```text
13_latent_world_model/
├── README.md
├── latent_world_model.py
├── rollout_auditor.py
├── docs/
├── experiments/
├── results/
├── robot/
└── tests/
```

---

## Quick Start

```bash
# Train the latent world model on Dingo command-motion pairs
python scripts/research_missions/train_transition.py

# Run the rollout audit
python contributions/13_latent_world_model/experiments/eval_world_model_rollout.py
```

---

## Metrics

| Metric | Meaning |
|---|---|
| Speed MSE | Mean squared error of predicted speed vs ground truth |
| Relative MSE reduction | (persistence_MSE − learned_MSE) / persistence_MSE |
| Rollout prediction error | Mean error between imagined and executed trajectory |
| Imagined return | Expected discounted reward over H-step rollout |
| Irreversibility flag rate | Fraction of imagined states flagged as non-recoverable |

---

## Scientific Contribution

The C13 contribution is not simply:

> Train a dynamics model on robot motion data.

It is stronger:

> Perform imagined multi-step rollouts in latent space before committing to real actions, and penalise rollouts that lead to irreversible latent states — making action selection risk-aware through internal simulation rather than reactive replanning.

The irreversibility penalty connects the world model directly to DynNav's core returnability theory (C04), creating a planning agent that is cautious about irreversible futures even before they occur.

---

## Integration

- **Feeds into:** C04 returnability — imagined rollouts are evaluated for recoverability
- **Uses:** core RSSM as an internal dynamics model for the DynNav planner
- **Can augment:** C03 belief-risk planning by providing imagined future belief states
- **Informs:** C05 safe-mode activation — if no imagined rollout has a safe return, trigger safe mode
- **Monitored by:** C08 IDS — if imagined vs actual trajectory diverges abnormally, raise alarm

Recommended runtime interface:

```text
world_model_output = {
    best_action: np.ndarray,
    best_rollout: ImaginaryRollout,
    imagined_return: float,
    irreversible_flag: bool,
    prediction_error: float
}
```

---

## Limitations

- The RSSM implementation is a numpy stub; a production version requires PyTorch GRU + MLP layers.
- The deterministic 8-state transition is not a full stochastic RSSM.
- Evaluation uses a shared short profile; long-horizon generalization is not established.
- Imagined rollouts use the learned dynamics, not a simulator; model error accumulates over horizon H.
- Independent longer-horizon stochastic world-model validation is an open scientific gate.

---

## Next Research Step

The strongest extension is returnability-aware imagination:

```text
imagined rollout
      ↓
for each imagined state z_t:
    compute R(z_t, H) using C04 returnability module
      ↓
penalise rollouts where R drops below threshold
      ↓
select action that maximises return while maintaining R > R_min
```

This would create a formally safe imagined planning loop that connects C13 latent world modelling directly to C04 returnability theory.

---

## Conclusion

Contribution 13 gives DynNav a forward-looking decision process: rather than reacting to what has happened, Orion imagines what might happen across multiple futures before choosing an action.

The rollout auditor provides a principled mechanism for validating model accuracy in deployment, flagging when the learned dynamics diverge from the real world.

[Research dossier](RESEARCH_DOSSIER_EN.md) · [MR.CLAM rollout evidence](../../evidence/c13_mrclam_cross_robot_rollout_2026-12-10.json) · [DreamerV3 reference](https://arxiv.org/abs/2301.04104)

## Registered research scope (baseline status)

Predict future states conditioned on observed actions.

Recorded Dingo dynamics workflow exists; independent sequence transfer and learned latent-model efficacy not established here.

Train on recorded command-motion pairs and evaluate held-out sequences and rollout error by horizon.

## Dataset validation gate

Official source: <https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/>

Retained report: [MR.CLAM rollout evidence](../../evidence/c13_mrclam_cross_robot_rollout_2026-12-10.json).

Independent longer-horizon stochastic world-model validation missing.

---

## Navigation

- [DynNav project root](../../README.md)
- [Parent directory guide](../README.md)
