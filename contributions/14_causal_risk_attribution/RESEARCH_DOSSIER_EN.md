# Contribution 14 — Causal Risk Attribution and Root-Cause Evaluation

## Authentic recorded-data and ROS 2 evidence

- **Recorded source:** [Dingo odometry + RoboNar candidate](https://huggingface.co/datasets/robonar/robonar).
- **Evaluation:** Real motion context with explicitly hypothetical SCM contrasts.
- **Retained evidence:** [report](../../evidence/c14_robonar_annotation_audit_2026-12-10.json) · [replay workflow](../../.github/workflows/c14-real-dingo-hypothetical-scm.yml).
- **Open scientific gate:** Real interventions and independent causal labels absent.
- **Boundary:** Recorded-data replay and generated Gazebo observations are separate; neither is a new physical DynNav trial.

<!-- dynnav-research-video:start -->
### Dedicated ROS 2 / Gazebo recording

![C14 original simulation excerpt](robot/research_video.gif)

[Full MP4, metadata and experiment artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49654238684/artifacts/16935820754) · [Video provenance](robot/research_video.json)

Scope: scoped experiment; exit 0 (execution only). Original simulation footage, not a physical robot or proof of efficacy.
<!-- dynnav-research-video:end -->


> **Executed C14 corrected SCM and real-recorded-data diagnostic:** [REAL_DINGO_PAIRED_SCM_AUDIT.md](REAL_DINGO_PAIRED_SCM_AUDIT.md) documents the paired-exogenous-noise counterfactual fix, DAG validation tests, negative 40% synthetic known-root top-1 accuracy, and actual Dingo odometry speed-change analysis with strictly **hypothetical** SCM interventions. No real causally identified robot hazard or physical C14-controlled navigation is claimed.

## Recorded Gazebo motion · C14

![C14 Gazebo](robot/rendered.gif)

### What was implemented and measured — Socrates

| Stage | Evidence |
|---|---|
| Method | Use a structural-model proxy to modify motion in response to measured heading disagreement; assess recorded annotations separately. |
| Execution and result | 107 nonzero linear commands modified; scoped route gate passed. |
| Limitations | Model counterfactuals are not independently identified physical causes. |

**Files:** [execution code](../../scripts/research_missions/feedback.py) · [measured report](../../robots/fourteen_run_49315459750.json) · [run 49315459750](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49315459750) · [SDF](robot/model.sdf) · [docs](docs/) · [experiments](experiments/) · [tests](tests/).

**Data and reproduction:** [c14_robonar_annotation_audit_2026-12-10.json](../../evidence/c14_robonar_annotation_audit_2026-12-10.json). [Run the fleet](../../robots/README.md#run-one-or-more-robots) · [verify the recordings](../../scripts/rendered_fleet/extract_verified.py). The GIF contains five original frames from motion commissioning, not a video of the separate algorithm-specific mission. Full validation remains open.


Independent verification of all 5 original frames, SHA-256 digests and MCAP messages: [fleet verification report](../../robots/rendered_verification_49300308130.json). Rendering evidence does not certify a complete research mission or physical robot.

Five observed camera frames. Motion commissioning recorded scan × 28, rgb × 16. The shared batch MCAP contains 3961 messages. This simulation checks motion and sensors only.

[Frame](robot/rendered.png) · [Trajectory](robot/rendered.csv) · [Metadata](robot/rendered.json) · [ROS bag](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49300308130/artifacts/16759252324)

## Socrates — dedicated C14 research robot

![Socrates robot design and intended function](robot/overview.svg)

**Intended mission:** Attribute failure causes. Sensors: imu, lidar, rgb. Dedicated Gazebo model and ROS 2 topics `/model/c14/...`.

[Robot architecture, operation and limits](robot/README.md) · [SDF](robot/model.sdf) · [ROS 2/Gazebo runs and trajectory artifacts](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/research-robot-fleet.yml).

The image is a design schematic. Initial commissioning measures simulator motion and messages, not validation of the intended mission or a physical robot.

### Measured ROS 2 / Gazebo execution — 2026-12-14

![Measured Socrates trajectory and speed](robot/measured_commissioning.svg)

**PASS — motion commissioning:** displacement 0.511 m, 101 world pose samples, 101 wheel odometry messages and 106 IMU messages. This is executed simulation, not physical robot data. The motion check does not establish contribution mission efficacy.

[Measured JSON](robot/measured_commissioning.json) · [Raw run artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965/artifacts/16753534888)



[Ελληνικά](README_GR.md)

## Authentic data — 2026-12-10 update

**Research objective:** Distinguish causal intervention effects from associations.

**Evidence status:** Controlled mathematical studies are not observed physical interventions.

**Next scientific gate:** Acquire documented interventions and independent outcome labels; state identification assumptions and test confounding.

Offline observations do not establish physical robot execution. Synthetic studies remain historical/software controls, not authentic-data acceptance evidence. [Repository-wide plan](../../docs/AUTHENTIC_DATA_TRANSITION.md).


[![Module](https://img.shields.io/badge/Module-14-purple)](.) [![Type](https://img.shields.io/badge/Type-Causal%20AI-blue)](.) [![Status](https://img.shields.io/badge/Status-Core%20Upgraded-brightgreen)](.)

> **Reproducible paired intervention benchmark:** [PAIRED_CAUSAL_VALIDATION_REPORT.md](PAIRED_CAUSAL_VALIDATION_REPORT.md) records the actually executed 250 injected episodes, same-noise factual/counterfactual tests, overall **62.8%** top-1 accuracy and important failures on localization/map-accuracy causes. All are hand-specified synthetic SCM interventions, **not actual causal robot experiments**.

> **Restored historical source diagnostic:** [REAL_DINGO_PAIRED_SCM_AUDIT.md](REAL_DINGO_PAIRED_SCM_AUDIT.md) retains the source-bound Dingo odometry proxy and the previous paired-noise SCM regression evidence from PR #233. The real speed changes are not confirmed sensor faults. The historical workflow results apply to the historical revisions, not to the reconciled December branch. Both the 250-case study and the original five-case study remain distinct.

## Plain-language summary

When a robot fails, it is not enough to say:

```text
The risk was high.
```

The more useful question is:

```text
Why did the risk become high?
```

Contribution 14 uses a Structural Causal Model to reason about navigation failures. It asks counterfactual questions such as:

```text
Would the collision still have happened if sensor noise had been zero?
Would the failure disappear if map accuracy had been restored?
```

The upgraded version adds benchmark cases with known injected root causes, so causal attribution can be evaluated rather than only described.

---

## Research Question

> **RQ14:** Can counterfactual causal reasoning identify root causes of navigation failure more usefully than correlation or anomaly flags alone?

This contribution studies:

- structural causal models,
- observational queries,
- counterfactual interventions,
- average causal effects,
- root-cause ranking,
- synthetic injected failure causes,
- attribution accuracy.

---

## Conceptual Pipeline

```text
navigation failure episode
      ↓
SCM observational query
      ↓
counterfactual interventions
      ↓
root-cause ranking
      ↓
attribution benchmark
      ↓
targeted mitigation recommendation
```

---

## Causal Graph

The default SCM uses the following simplified causal structure:

```text
sensor_noise → localization_error → obstacle_detection → path_risk → collision
            ↘ map_accuracy        ↗
```

Interpretation:

- sensor noise can degrade localization,
- sensor noise can reduce map accuracy,
- localization error and sensor noise can degrade obstacle detection,
- poor map accuracy and poor obstacle detection increase path risk,
- path risk and localization error increase the hand-defined collision index (not a calibrated probability).

---

## Existing SCM Methods

| Method | Description |
|---|---|
| `observational_query(noise)` | Forward evaluation through the causal graph |
| `counterfactual_query(noise, intervention)` | Intervention-style query using the same episode noise |
| `average_causal_effect(X, Y, ...)` | Monte-Carlo ACE estimation |
| `root_cause_ranking(noise)` | Paired zero-intervention effect ranking (not Shapley values) |

---

## New Upgrade Added

C14 now includes:

```text
causal_attribution_evaluator.py
```

This evaluator measures whether the SCM recovers known injected root causes.

It reports:

- predicted root cause,
- true root-cause rank,
- top-1 correctness,
- baseline outcome value,
- counterfactual outcome value,
- counterfactual risk reduction,
- full root-cause ranking.

---

## Files

```text
14_causal_risk_attribution/
├── README.md
├── causal_risk.py
├── causal_attribution_evaluator.py
├── docs/
│   └── SCIENTIFIC_UPGRADE.md
├── experiments/
│   └── eval_root_cause_attribution.py
└── results/
    └── c14_root_cause_attribution.csv
```

---

## Quick Start

Run the new root-cause attribution benchmark:

```bash
python contributions/14_causal_risk_attribution/experiments/eval_root_cause_attribution.py
```

This generates:

```text
contributions/14_causal_risk_attribution/results/c14_root_cause_attribution.csv
```

---

## Benchmark Cases

The new benchmark includes synthetic failure episodes with known root causes:

| Case | Injected root cause |
|---|---|
| `sensor_noise_failure` | sensor noise |
| `localization_drift_failure` | localization error |
| `map_accuracy_failure` | map accuracy |
| `obstacle_detection_failure` | obstacle detection |
| `path_risk_failure` | path risk |

For each case, the benchmark checks whether the SCM ranking places the true cause near the top.

---

## Metrics

| Metric | Meaning |
|---|---|
| Top-1 accuracy | Whether the highest-ranked cause is the true injected cause |
| True-cause rank | Rank position of the true injected cause |
| Counterfactual outcome | Failure outcome after intervening on the true cause |
| Counterfactual reduction | Baseline outcome minus counterfactual outcome |
| Full ranking | Ordered attribution scores for all candidate causes |

---

## Scientific Contribution

The upgraded C14 contribution is not simply:

> Build a causal graph for navigation failures.

It is stronger:

> Evaluate whether a causal root-cause attribution method recovers known injected failure causes and whether counterfactual interventions reduce predicted collision risk.

This makes the module scientifically testable.

---

## Integration

- **Receives:** anomaly evidence from C08 security / IDS
- **Receives:** risk and failure data from C03, C04, C05, and C12
- **Supports:** C20 multimodal failure explanation
- **Can use:** C25 adversarial attack simulator to create controlled causal failures
- **Can guide:** targeted safe-mode or replanning mitigation after failure

Recommended runtime interface:

```text
failure_episode = {
    sensor_noise,
    localization_error,
    map_accuracy,
    obstacle_detection,
    path_risk,
    collision
}
```

---

## Limitations

- The SCM is hand-specified and simplified.
- Synthetic injected causes are useful for benchmark sanity checks but do not prove real-world causal validity.
- Root-cause rankings depend on the structural equations.
- Real deployment requires validating the causal graph with robot logs and expert knowledge.
- Counterfactual results should be interpreted as model-based explanations, not guaranteed physical truth.

---

## Next Research Step

The strongest extension is intervention-guided repair:

```text
failure episode
      ↓
causal attribution
      ↓
targeted mitigation
      ↓
replay / validation
```

This would turn C14 from a post-hoc diagnostic module into a prescriptive repair module.

---

## Conclusion

Contribution 14 establishes the causal failure-analysis layer of DynNav.

The upgraded version makes the module stronger by evaluating root-cause attribution on known injected failures and measuring counterfactual risk reduction.

[C14 experimental scope and outstanding checks](../../docs/RESEARCH_PROGRESS_MATRIX.md#c14)

[Experimental results and limitations](../../docs/PHASE2_RESULTS.md)

## Independent original failure annotation candidate

[Pinned RoboNar original annotations](https://huggingface.co/datasets/robonar/robonar/blob/94a16bbea48bfacf8f0c9d0735a93f9e269db6cf/annotations.json): [byte acquisition and day holdout](../../.github/workflows/independent-semantic-failure.yml) pending. Expert reasons are not identified causal effects. [Paired physical intake](../../docs/INDEPENDENT_REAL_WORLD_GAP_PROGRAMME.md) requires actual matched outcomes.

### Verified original independent data result

RoboNar: original source JSON contains 65 episodes, 52 with annotations and 71 events; seven collection-day-disjoint folds, annotation-presence baseline Brier 0.17045. Two plural-key and one timestamp format anomalies retained. Not observed causal interventions or verified recovery. [Original artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49666375719/artifacts/16939498342).

[Retained result hashes and metrics](../../evidence/independent_real_data_verified_2026-12-16.json). Physical DynNav trials: zero.
