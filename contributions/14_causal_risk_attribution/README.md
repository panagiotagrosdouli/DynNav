<h1 align="center">Socrates · C14</h1>
<p align="center"><strong>Causal Risk Attribution</strong></p>
<p align="center">DynNav · Panagiota Grosdouli</p>
<p align="center"><a href="README_GR.md">Ελληνικά</a> · <a href="robot/README.md">Socrates</a> · <a href="RESEARCH_DOSSIER_EN.md">Research dossier</a></p>

<!-- dynnav-research-video:start -->
### Dedicated ROS 2 / Gazebo recording

![C14 original simulation excerpt](robot/research_video.gif)

[Full MP4, metadata and experiment artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/52960551589/artifacts/18328792172) · [Video provenance](robot/research_video.json)

Scope: scoped experiment; exit 0 (execution only). Original simulation footage, not a physical robot or proof of efficacy.
<!-- dynnav-research-video:end -->

<!-- replicated-study:start -->
**Replicated simulation test: supported.** Mechanism anomaly names the injected cause more often when the causal model is known.

Top-1 cause accuracy (higher is better): 0.939 against 0.492 for the baseline (largest deviation); difference 0.447 [0.44, 0.454], 95% CI, 200 paired units. [Protocol, limits and all results](../../research_experiments/replicated/README.md).
<!-- replicated-study:end -->

## Authentic recorded-data and ROS 2 evidence

- **Recorded source:** [RoboNAR dataset](https://huggingface.co/datasets/robonar/robonar).
- **Evaluation:** Synthetic known-root test: 40% top-1 causal attribution accuracy (negative result); recorded Dingo odometry with hypothetical SCM interventions; 107 nonzero linear commands modified.
- **Retained evidence:** [annotation audit](../../evidence/c14_robonar_annotation_audit_2026-12-10.json) · [paired SCM audit](REAL_DINGO_PAIRED_SCM_AUDIT.md).
- **Open scientific gate:** Real interventions, independent causal labels, and explicit identification assumptions are absent.
- **Boundary:** Controlled mathematical SCM studies are not observed physical interventions.

## Recorded Gazebo motion · C14

### What was implemented and measured — Socrates

| Stage | Evidence |
|---|---|
| Method | Structural Causal Model with CausalNode graph; paired counterfactual contrast Y_x(u) − Y_{x'}(u) with shared exogenous state u |
| Execution and result | 40% top-1 attribution accuracy on synthetic known-root test (negative result); 107 nonzero Gazebo commands modified |
| Limitations | Physical causal identification not established; identification assumptions not stated |

**Files:** [causal_risk.py](causal_risk.py) · [causal_attribution_evaluator.py](causal_attribution_evaluator.py) · [experiments](experiments/) · [tests](tests/).

**Data and reproduction:** [c14_robonar_annotation_audit_2026-12-10.json](../../evidence/c14_robonar_annotation_audit_2026-12-10.json).

## Socrates — dedicated C14 research robot

![Socrates robot design and intended function](robot/overview.svg)

**Intended mission:** Attribute navigation failures to their root causal factors using counterfactual reasoning.

| Engineering schematic | Measured simulated motion |
|:---:|:---:|
| ![Socrates](robot/overview.svg) | ![Trajectory](robot/measured_commissioning.svg) |

[Robot architecture, operation and limits](robot/README.md) · [Fleet guide](../../robots/README.md).

[Ελληνικά](README_GR.md)

## Plain-language summary

When a robot navigation attempt fails, the question "what went wrong?" has many possible answers: sensor noise, map error, planner choice, or unexpected obstacle. Anomaly detectors (Contribution 08) can identify that something went wrong, but not why.

Contribution 14 uses Structural Causal Models (SCMs) to answer the why question. An SCM is a directed acyclic graph where each node represents a variable and each edge represents a causal mechanism. By intervening on individual nodes (setting a variable to a fixed value regardless of its causes), the SCM can distinguish correlation from causation and identify which factor was the root cause of a failure.

Counterfactual queries ask: "what would have happened if sensor X had not failed?" by evaluating the same exogenous noise u under a different intervention. This enables targeted interventions — fixing the actual cause rather than a correlated symptom — and reduces repeated failure patterns.

---

## Research Question

> **RQ14:** Can counterfactual reasoning in a structural causal model reduce repeated navigation failures by identifying root causes rather than correlated symptoms?

This contribution studies:

- structural causal models (SCMs) for robot navigation,
- causal intervention: do(X = x),
- counterfactual contrast: Y_x(u) − Y_{x'}(u),
- causal attribution accuracy,
- root cause identification for navigation failures,
- paired counterfactual audit methodology,
- causal identification assumptions.

---

## Conceptual Pipeline

```text
observed navigation failure event
        ↓
CausalRiskGraph (CausalNode DAG)
  nodes: sensor_noise, obstacle, map_error, planner, outcome
        ↓
abduction: infer exogenous noise u from observation
        ↓
counterfactual intervention: do(sensor_noise = 0)
        ↓
prediction: re-evaluate CausalNode graph with intervention
        ↓
counterfactual contrast: Y_do(sensor=0)(u) − Y_observed(u)
        ↓
CausalAttributionReport: root cause, attribution score, confidence
        ↓
CausalAttributionEvaluator: accuracy vs ground-truth root causes
```

---

## Existing Components

| Class / Function | File | Purpose |
|---|---|---|
| `NodeType` | `causal_risk.py` | Enum: EXOGENOUS / ENDOGENOUS |
| `CausalNode` | `causal_risk.py` | Node with name, parents, structural equation |
| `CausalRiskGraph` | `causal_risk.py` | Full SCM DAG with intervention and counterfactual evaluation |
| `CounterfactualResult` | `causal_risk.py` | Factual vs counterfactual outcome contrast |
| `CausalAttributionEvaluator` | `causal_attribution_evaluator.py` | Scores attribution accuracy vs known ground truth |

---

## Files

```text
14_causal_risk_attribution/
├── README.md
├── causal_risk.py
├── causal_attribution_evaluator.py
├── docs/
├── experiments/
├── robot/
└── tests/
```

---

## Quick Start

```bash
# Run causal attribution evaluation
python contributions/14_causal_risk_attribution/experiments/eval_causal_attribution.py

# Run the paired SCM audit
python causal_attribution_evaluator.py
```

---

## Metrics

| Metric | Meaning |
|---|---|
| Top-1 attribution accuracy | Fraction of failures where the top-ranked causal factor matches ground truth |
| Counterfactual contrast | Y_x(u) − Y_{x'}(u): magnitude of causal effect |
| Identification validity | Whether the causal estimate is identifiable from the DAG structure |
| Root cause precision | Fraction of attributed causes that are true causes |
| Intervention effect size | Change in outcome probability under do(X = x) |

---

## Scientific Contribution

The C14 contribution is not simply:

> Detect which factors correlate with navigation failures.

It is stronger:

> Apply structural causal models with explicit interventional queries to distinguish root causes from correlated factors — enabling targeted interventions that address the actual mechanism of failure rather than its observable symptom.

The 40% top-1 accuracy on the synthetic test is an honest negative result: it establishes that the current SCM structure is insufficient for reliable attribution on the test graph, motivating better causal graph construction.

---

## Integration

- **Feeds into:** C08 IDS — causal attribution identifies which sensor caused an anomaly, not just that one occurred
- **Uses:** C04 returnability — if map_error is the attributed cause, return paths derived from that map are suspect
- **Augments:** C05 safe mode — if causal attribution identifies imminent irrecoverable failure, trigger return early
- **Can inform:** C02 calibration — if sensor_noise is the attributed root cause, trigger recalibration
- **Connects to:** C13 world model — counterfactual rollouts in latent space mirror physical counterfactual reasoning

Recommended runtime interface:

```text
causal_output = {
    root_cause: str,
    attribution_score: float,
    counterfactual_contrast: float,
    intervention: str,         # "do(sensor_noise=0)"
    identifiable: bool,
    confidence: float
}
```

---

## Limitations

- The 40% top-1 accuracy on the synthetic test is a negative result; reliable attribution is not established.
- Real interventions on a physical robot require controlled experiments, not just recorded odometry.
- The SCM structure (which nodes to include, which edges to draw) requires domain knowledge and is not learned from data here.
- Identification assumptions (no hidden confounders, correct graph structure) are not independently verified.
- Physical causal identification is not established.

---

## Next Research Step

The strongest extension is data-driven causal graph learning:

```text
recorded navigation trajectories with failure labels
      ↓
causal discovery algorithm (PC algorithm / GES / NOTEARS)
      ↓
learned causal DAG
      ↓
SCM with identified structural equations
      ↓
intervention analysis on new failure events
```

This would remove the requirement for hand-crafted causal graphs and connect C14 to the DynNav benchmark data pipeline.

---

## Conclusion

Contribution 14 brings causal reasoning into DynNav's failure analysis toolkit: rather than asking "what happened?", Socrates asks "what caused it?" and "what would have happened differently?"

The honest negative result (40% attribution accuracy) is a research finding in itself: it shows that naive SCM construction is insufficient and motivates better graph structure, identification analysis, and data-driven causal discovery.

[Research dossier](RESEARCH_DOSSIER_EN.md) · [Paired SCM audit](REAL_DINGO_PAIRED_SCM_AUDIT.md) · [Pearl 2009](https://doi.org/10.1017/CBO9780511803161)

## Dataset validation gate

<https://huggingface.co/datasets/robonar/robonar>

Real interventions and independent causal labels absent.

## Registered research scope (baseline status)

Distinguish causal intervention effects from associations.

Controlled mathematical studies are not observed physical interventions.

Acquire documented interventions and independent outcome labels; state identification assumptions and test confounding.

## Fault recovery benchmark (30 December 2026)

The registered ranking forces each node to zero, but the healthy value of `map_accuracy` and `obstacle_detection` is one, and nodes downstream of a fault also score highly. `mechanism_anomaly_ranking` first recovers each node's own noise from the observed values, then ranks the deviation its parents do not explain.

Top-1 recovery over 2,000 random episodes with one injected fault (chance is 0.20):

| Measurement noise | Outcome magnitude | Zero intervention | Neutral intervention | Mechanism anomaly |
|---:|---:|---:|---:|---:|
| 0 | 0.484 | 0.526 | 0.450 | **0.984** |
| 0.05 | 0.477 | 0.523 | 0.450 | **0.923** |
| 0.10 | 0.465 | 0.522 | 0.455 | **0.817** |

At noise 0.10, faults in `obstacle_detection` and `path_risk` are recovered in about 0.62 of episodes. The method knows the exact hand-written model and sees every node, so this is an upper bound and not evidence of causal discovery on robot data.

```bash
python contributions/14_causal_risk_attribution/experiments/eval_root_cause_recovery.py --out /tmp/c14.csv
```

---

## Navigation

- [DynNav project root](../../README.md)
- [Parent directory guide](../README.md)
