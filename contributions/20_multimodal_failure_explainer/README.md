# Contribution 20 — Multimodal Failure Explainer and Report Quality Evaluation

<!-- replicated-study:start -->
**Replicated simulation test: supported.** Explanations that use the event's own measurements name the cause more often when the causal model is known.

Top-1 cause accuracy (higher is better): 0.942 against 0.207 for the baseline (the fixed answer given before this study); difference 0.735 [0.722, 0.748], 95% CI, 200 paired units. [Protocol, limits and all results](../../research_experiments/replicated/README.md).
<!-- replicated-study:end -->

## Authentic recorded-data and ROS 2 evidence

- **Recorded source:** [Dingo + UCI execution failures; RoboNar candidate](https://doi.org/10.24432/C5M89N).
- **Evaluation:** Actual recorded command-motion discrepancies and labeled manipulation episodes; separate simulator failure capture.
- **Retained evidence:** [report](../../evidence/c20_c22_real_dingo_training_2026-12-14.json) · [replay workflow](../../.github/workflows/c20-c25-authentic-dingo.yml).
- **Open scientific gate:** No independently reviewed multimodal navigation causal labels; manipulation domain differs.
- **Boundary:** Recorded-data replay and generated Gazebo observations are separate; neither is a new physical DynNav trial.

<!-- dynnav-research-video:start -->
### Dedicated ROS 2 / Gazebo recording

![C20 original simulation excerpt](robot/research_video.gif)

[Full MP4, metadata and experiment artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/52960551589/artifacts/18329715230) · [Video provenance](robot/research_video.json)

Scope: scoped experiment; exit 0 (execution only). Original simulation footage, not a physical robot or proof of efficacy.
<!-- dynnav-research-video:end -->

## Real measured wrench diagnostic — 2026-12-11

[UCI five-task replay](../../evidence/c20_wrench_diagnosis_2026-12-11.json): 463 measured examples, 251 unique signals; within-task duplicate grouping and two contradictory rows excluded. Force-only 3NN 55.32–97.44% accuracy across tasks. Not navigation failure explanation or causal attribution.

## Recorded Gazebo motion · C20

![C20 Gazebo](robot/rendered.gif)

### What was implemented and measured — Clarity

| Stage | Evidence |
|---|---|
| Method | Fit a frozen CLIP/telemetry marker classifier; separate navigation-failure capture workflow records synchronized camera, LiDAR and motion with grouped splits. |
| Execution and result | 15/16 held-out marker appearances correct; Brier 0.0664; scoped motion error 0.04288 m. Separate failure workflow not yet verified. |
| Limitations | Marker appearance is not a causal explanation; independent review and completed failure-run evaluation remain open. |

**Files:** [implementation or weights](../../scripts/rendered_fleet/failure_capture.py) · [measured report](../../scripts/rendered_fleet/visual_probe.json) · [run 49317507388](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49317507388) · [SDF](robot/model.sdf) · [docs](docs/) · [experiments](experiments/).

**Data and reproduction:** [clarity.json](../../experiments/recorded_pilots/clarity.json) · [c20_c22_real_dingo_training_2026-12-14.json](../../evidence/c20_c22_real_dingo_training_2026-12-14.json) · [c20_uci_recorded_failure_2026-12-14.json](../../evidence/c20_uci_recorded_failure_2026-12-14.json). [Run the fleet](../../robots/README.md#run-one-or-more-robots) · [verify the recordings](../../scripts/rendered_fleet/extract_verified.py). The GIF contains five original frames from motion commissioning, not a video of the separate algorithm-specific mission. Full validation remains open.

Independent verification of all 5 original frames, SHA-256 digests and MCAP messages: [fleet verification report](../../robots/rendered_verification_49300308130.json). Rendering evidence does not certify a complete research mission or physical robot.

Measured scoped feedback gate: terminal error 0.04288 m ([artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49317507388/artifacts/16768588170)). Scope: CLIP marker feedback; not navigation failure classification or explanation.

Five observed camera frames. Motion commissioning recorded scan × 27, rgb × 16. The shared batch MCAP contains 4015 messages. This simulation checks motion and sensors only.

[Frame](robot/rendered.png) · [Trajectory](robot/rendered.csv) · [Metadata](robot/rendered.json) · [ROS bag](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49300308130/artifacts/16759187229)

## New executed authentic-data experiments — 2026-12-14

463 labeled real manipulation episodes, 6,945 wrench samples; Dingo 2,305 aligned motion/command steps. Real manipulation labels are not navigation failure labels; Dingo discrepancies are unlabeled.

[Evidence 1](../../evidence/c20_uci_recorded_failure_2026-12-14.json) · [Evidence 2](../../evidence/c20_c22_real_dingo_training_2026-12-14.json) · [C01–C26 evidence inventory](../../docs/studies/C01_C26_EXECUTED_AUTHENTIC_GAZEBO_2026-12-14.md).

## Clarity — dedicated C20 research robot

![Clarity robot design and intended function](robot/overview.svg)

**Intended mission:** Explain an observed failure. Sensors: imu, lidar, rgb. Dedicated Gazebo model and ROS 2 topics `/model/c20/...`.

[Robot architecture, operation and limits](robot/README.md) · [SDF](robot/model.sdf) · [ROS 2/Gazebo runs and trajectory artifacts](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/research-robot-fleet.yml).

The image is a design schematic. Initial commissioning measures simulator motion and messages, not validation of the intended mission or a physical robot.

### Measured ROS 2 / Gazebo execution — 2026-12-14

![Measured Clarity trajectory and speed](robot/measured_commissioning.svg)

**PASS — motion commissioning:** displacement 0.510 m, 101 world pose samples, 101 wheel odometry messages and 107 IMU messages. This is executed simulation, not physical robot data. The motion check does not establish contribution mission efficacy.

[Measured JSON](robot/measured_commissioning.json) · [Raw run artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965/artifacts/16752659194)

[Ελληνικά](README_GR.md)

## Authentic data — 2026-12-10 update

**Research objective:** Generate explanations grounded in actual execution evidence.

**Evidence status:** Historical demonstrations are not validated explanations of real failures.

**Next scientific gate:** Use recorded failure logs with independent cause review; evaluate factual attribution and abstention.

Offline observations do not establish physical robot execution. Synthetic studies remain historical/software controls, not authentic-data acceptance evidence. [Repository-wide plan](../../docs/AUTHENTIC_DATA_TRANSITION.md).

[![Module](https://img.shields.io/badge/Module-20-purple)](.) [![Type](https://img.shields.io/badge/Type-XAI%20%2F%20Diagnostics-blue)](.) [![Status](https://img.shields.io/badge/Status-Core%20Upgraded-brightgreen)](.)

## Plain-language summary

When a robot fails, a human operator should not have to inspect raw logs line by line.

Contribution 20 generates a structured, human-readable failure report that combines:

- scene context,
- causal root-cause analysis,
- STL / safety-monitor evidence,
- suggested corrective actions.

The upgraded version adds report-quality evaluation:

> The explainer is not judged only by whether it produces text, but by whether the report is complete, causally useful, action-oriented, and ready for an operator.

---

## Research Question

> **RQ20:** Can automated multimodal failure explanations reduce debugging effort by producing complete, causal, and actionable robot failure reports?

This contribution studies:

- failure-event representation,
- causal root-cause summaries,
- STL robustness summaries,
- corrective-action generation,
- human-readable Markdown reports,
- report-quality scoring,
- operator-readiness evaluation.

---

## Conceptual Pipeline

```text
failure event
      ↓
scene description + causal attribution + STL robustness
      ↓
structured failure report
      ↓
report-quality evaluator
      ↓
operator-ready diagnosis or missing-evidence warning
```

---

## Existing Components

The original C20 implementation includes:

- `FailureType`,
- `FailureEvent`,
- `FailureReport`,
- `MultimodalFailureExplainer`,
- scene-description fallback,
- causal root-cause integration,
- STL robustness summary,
- corrective-action templates,
- Markdown and dictionary report output.

---

## New Upgrade Added

C20 now includes:

```text
failure_report_evaluator.py
```

This evaluator scores generated reports using:

- completeness score,
- root-cause recall,
- corrective-action relevance,
- STL coverage,
- operator readiness,
- total report-quality score.

---

## Files

```text
20_multimodal_failure_explainer/
├── README.md
├── multimodal_failure_explainer.py
├── failure_report_evaluator.py
├── docs/
│   └── SCIENTIFIC_UPGRADE.md
├── experiments/
│   └── eval_failure_report_quality.py
└── results/
    └── c20_failure_report_quality.csv
```

---

## Quick Start

Generate a failure report:

```python
from contributions.20_multimodal_failure_explainer.multimodal_failure_explainer import (
    MultimodalFailureExplainer,
    FailureEvent,
    FailureType,
)

explainer = MultimodalFailureExplainer(use_vlm=False, use_causal=True)

event = FailureEvent(
    failure_type=FailureType.COLLISION,
    timestamp=12.5,
    robot_pos=(3.2, 4.1),
    robot_vel=(0.3, 0.0),
    sensor_readings={"min_obstacle_dist": 0.15},
    stl_robustness={"always_keep_distance": -0.3},
)

report = explainer.explain(event)
print(report.to_markdown())
```

Run the new report-quality benchmark:

```bash
python contributions/20_multimodal_failure_explainer/experiments/eval_failure_report_quality.py
```

This generates:

```text
contributions/20_multimodal_failure_explainer/results/c20_failure_report_quality.csv
```

---

## Report Quality Metrics

| Metric | Meaning |
|---|---|
| Completeness score | Whether scene, causes, STL summary, actions, and confidence are present |
| Root-cause recall | Fraction of expected root causes mentioned in the report |
| Corrective-action relevance | Fraction of expected action keywords covered |
| STL coverage | Whether safety-monitor evidence is included when required |
| Operator readiness | Whether the report is sufficiently complete and actionable |
| Total score | Weighted combined report-quality score |

---

## Scientific Contribution

The upgraded C20 contribution is not simply:

> Generate a failure report.

It is stronger:

> Evaluate whether generated failure reports contain the information an operator needs: what happened, why it likely happened, which safety constraints were violated, and what corrective actions should be tried.

This makes explainability measurable instead of purely qualitative.

---

## Integration

- **Uses:** C14 causal root-cause attribution
- **Uses:** C18 STL / CBF safety-shield evidence
- **Explains:** C19 mission-plan validation failures
- **Explains:** C08 IDS alerts and trust degradation
- **Explains:** C05 safe-mode activations
- **Can include:** C11 VLM scene descriptions when visual data is available

Recommended runtime interface:

```text
failure_report_input = {
    failure_event,
    scene_frame,
    causal_ranking,
    stl_robustness,
    planner_logs,
    sensor_readings
}
```

---

## Limitations

- Report-quality scoring is rule-based.
- Corrective-action relevance is keyword-based.
- The benchmark does not yet involve human operators.
- VLM scene explanation is optional and stubbed for offline reproducibility.
- Causal attribution quality depends on the SCM used by C14.

---

## Next Research Step

The strongest extension is human-in-the-loop evaluation:

```text
failure report
      ↓
operator diagnosis task
      ↓
debugging time + repair quality + trust rating
```

This would directly test whether automated explanations improve human debugging and replanning decisions.

---

## Conclusion

Contribution 20 establishes the failure-explanation layer of DynNav.

The upgraded version makes the module scientifically stronger by scoring explanation quality rather than only generating reports.

[C20 experimental scope and outstanding checks](../../docs/RESEARCH_PROGRESS_MATRIX.md#c20)

[Experimental results and limitations](../../docs/PHASE2_RESULTS.md)

## Independent original expert failure annotations

[Pinned RoboNar](https://huggingface.co/datasets/robonar/robonar/blob/94a16bbea48bfacf8f0c9d0735a93f9e269db6cf/annotations.json) provides expert reasons and recovery descriptions. [New original-byte acquisition and holdout diagnostic](../../.github/workflows/independent-semantic-failure.yml) pending. Sensor pairing, explanation model and causal interventions remain unvalidated.

### Verified original independent data result

RoboNar source acquisition and annotation audit passed: 65 episodes, 71 expert events, seven day-disjoint folds. Brier 0.17045 for annotation-presence baseline, not explanation accuracy or sensor-grounded causal model. [Original artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49666375719/artifacts/16939498342).

[Retained result hashes and metrics](../../evidence/independent_real_data_verified_2026-12-16.json). Physical DynNav trials: zero.

---

## Navigation

- [DynNav project root](../../README.md)
- [Parent directory guide](../README.md)
