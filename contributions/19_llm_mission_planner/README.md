# Contribution 19 — LLM Mission Planner and Mission-Plan Validation

<!-- replicated-study:start -->
**Replicated simulation test: supported.** The keyword parser recovers the intended order more often. No language model is used.

Exact waypoint sequence (higher is better): 0.504 against 0.194 for the baseline (known zones found as substrings); difference 0.311 [0.285, 0.337], 95% CI, 100 paired units. [Protocol, limits and all results](../../research_experiments/replicated/README.md).
<!-- replicated-study:end -->

## Authentic recorded-data and ROS 2 evidence

- **Recorded source:** [R2R human route instructions](https://bringmeaspoon.org/).
- **Evaluation:** New actual 783-query paraphrase retrieval on 11 unseen buildings; additional bounded Qwen generation job.
- **Retained evidence:** [report](../../evidence/dataset_program_c19_c26_c27_2026-12-14.json) · [replay workflow](../../.github/workflows/dataset-program.yml).
- **Open scientific gate:** Text-only known catalog; no image/metric waypoint grounding or deployed LLM.
- **Boundary:** Recorded-data replay and generated Gazebo observations are separate; neither is a new physical DynNav trial.

<!-- dynnav-research-video:start -->
### Dedicated ROS 2 / Gazebo recording

![C19 original simulation excerpt](robot/research_video.gif)

[Full MP4, metadata and experiment artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/52960551589/artifacts/18328962633) · [Video provenance](robot/research_video.json)

Scope: scoped experiment; exit 0 (execution only). Original simulation footage, not a physical robot or proof of efficacy.
<!-- dynnav-research-video:end -->

## Real dialogue and blind-label GPT-6.2 follow-up — 2026-12-11

[SCOUT baselines](../../evidence/c19_scout_dialogue_2026-12-11.json): 569 human-robot dialogue utterances, 13 participant-prefix groups; [GPT-6.2](../../evidence/c19_scout_gpt62_blind_results_2026-12-11.json) 58/60 command, 19/20 simple action end-to-end, one false command and one missed. Predictions frozen before gold scoring. Not native C19 integration, composite mission planning or actuation; model pretraining exposure unknown.

## Recorded Gazebo motion · C19

![C19 Gazebo](robot/rendered.gif)

### What was implemented and measured — Hermes

| Stage | Evidence |
|---|---|
| Method | Fit a two-zone linear head using frozen Qwen2.5-0.5B-Instruct features; pass a precomputed decision through the parser and allowlist. |
| Execution and result | Four authored paraphrases selected intended zones; scoped robot motion error 0.07311 m. |
| Limitations | No live unconstrained LLM inference or open-world language validation. |

**Files:** [implementation or weights](../../scripts/research_missions/language.py) · [measured report](../../scripts/research_missions/language.json) · [run 49317506900](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49317506900) · [SDF](robot/model.sdf) · [docs](docs/) · [experiments](experiments/) · [tests](tests/).

**Data and reproduction:** [evidence](../../docs/PHASE2_RESULTS.md). [Run the fleet](../../robots/README.md#run-one-or-more-robots) · [verify the recordings](../../scripts/rendered_fleet/extract_verified.py). The GIF contains five original frames from motion commissioning, not a video of the separate algorithm-specific mission. Full validation remains open.

Independent verification of all 5 original frames, SHA-256 digests and MCAP messages: [fleet verification report](../../robots/rendered_verification_49300308130.json). Rendering evidence does not certify a complete research mission or physical robot.

Measured scoped feedback gate: terminal error 0.07311 m ([artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49317506900/artifacts/16768258358)). Scope: Offline Qwen frozen features and fitted two-zone head; precomputed decision, not live LLM inference.

Five observed camera frames. Motion commissioning recorded rgb × 16. The shared batch MCAP contains 4015 messages. This simulation checks motion and sensors only.

[Frame](robot/rendered.png) · [Trajectory](robot/rendered.csv) · [Metadata](robot/rendered.json) · [ROS bag](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49300308130/artifacts/16759187229)

## Hermes — dedicated C19 research robot

![Hermes robot design and intended function](robot/overview.svg)

**Intended mission:** Convert instructions to reviewed missions. Sensors: imu, rgb. Dedicated Gazebo model and ROS 2 topics `/model/c19/...`.

[Robot architecture, operation and limits](robot/README.md) · [SDF](robot/model.sdf) · [ROS 2/Gazebo runs and trajectory artifacts](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/research-robot-fleet.yml).

The image is a design schematic. Initial commissioning measures simulator motion and messages, not validation of the intended mission or a physical robot.

### Measured ROS 2 / Gazebo execution — 2026-12-14

![Measured Hermes trajectory and speed](robot/measured_commissioning.svg)

**PASS — motion commissioning:** displacement 0.468 m, 101 world pose samples, 101 wheel odometry messages and 108 IMU messages. This is executed simulation, not physical robot data. The motion check does not establish contribution mission efficacy.

[Measured JSON](robot/measured_commissioning.json) · [Raw run artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965/artifacts/16752659194)

[Ελληνικά](README_GR.md)

## Authentic data — 2026-12-10 update

**Research objective:** Validate structured mission proposals before planning.

**Evidence status:** Merged #239 hardens rejection of untrusted inputs; real LLM inference and operator-grounded accuracy remain unverified here.

**Next scientific gate:** Use real operator commands with independently reviewed labels and identified model; no direct actuation.

Offline observations do not establish physical robot execution. Synthetic studies remain historical/software controls, not authentic-data acceptance evidence. [Repository-wide plan](../../docs/AUTHENTIC_DATA_TRANSITION.md).

[![Module](https://img.shields.io/badge/Module-19-purple)](.) [![Type](https://img.shields.io/badge/Type-LLM%20%2F%20NLP-blue)](.) [![Status](https://img.shields.io/badge/Status-Core%20Upgraded-brightgreen)](.)

## Plain-language summary

A robot should be able to receive a mission in natural language:

```text
Go to the kitchen, then check the corridor, then exit.
```

Contribution 19 translates natural-language mission instructions into structured waypoint sequences compatible with DynNav's planning backend.

The upgraded version adds mission-plan validation:

> The system does not only parse language. It checks whether the parsed mission is ordered correctly, executable, and constraint-aware.

---

## Research Question

> **RQ19:** Can natural-language mission specifications be converted into executable robot plans while preserving waypoint order, semantic validity, and safety/ethics constraints?

This contribution studies:

- LLM-based mission parsing,
- offline keyword fallback,
- semantic waypoint extraction,
- waypoint ordering,
- zone-map grounding,
- execution-readiness validation,
- forbidden-zone and duplicate-step detection.

---

## Conceptual Pipeline

```text
natural-language instruction
      ↓
LLM parser or keyword fallback
      ↓
ordered semantic waypoints
      ↓
zone-map grounding
      ↓
mission-plan validation
      ↓
execution-ready plan or repair request
```

---

## Existing Components

The original C19 implementation includes:

- `Waypoint`,
- `Mission`,
- `LLMPlannerConfig`,
- `LLMMissionPlanner`,
- local LLM endpoint support,
- OpenAI-compatible API support,
- offline keyword fallback,
- metric coordinate resolution through a zone map.

---

## New Upgrade Added

C19 now includes:

```text
mission_plan_evaluator.py
```

This evaluator checks whether a generated mission plan is usable.

It reports:

- predicted sequence,
- expected sequence,
- ordering accuracy,
- exact sequence match,
- unresolved waypoint count,
- duplicate waypoint count,
- forbidden-zone violations,
- missing required waypoints,
- execution-readiness verdict,
- confidence.

---

## Files

```text
19_llm_mission_planner/
├── README.md
├── llm_mission_planner.py
├── mission_plan_evaluator.py
├── docs/
│   └── SCIENTIFIC_UPGRADE.md
├── experiments/
│   └── eval_mission_plan_quality.py
└── results/
    └── c19_mission_plan_quality.csv
```

---

## Quick Start

Parse an instruction offline:

```python
from contributions.19_llm_mission_planner.llm_mission_planner import LLMMissionPlanner

planner = LLMMissionPlanner()
mission = planner.parse("go to the kitchen then the corridor and exit")

zone_map = {
    "kitchen": (2.0, 3.0),
    "corridor": (5.0, 1.0),
    "exit": (8.0, 0.0),
}
mission = planner.resolve_to_metric(mission, zone_map)
```

Run the new mission-quality benchmark:

```bash
python contributions/19_llm_mission_planner/experiments/eval_mission_plan_quality.py
```

This generates:

```text
contributions/19_llm_mission_planner/results/c19_mission_plan_quality.csv
```

---

## Mission Quality Metrics

| Metric | Meaning |
|---|---|
| Ordering accuracy | Fraction of expected waypoints in the correct position |
| Exact sequence match | Whether predicted sequence exactly matches expected sequence |
| Unresolved waypoints | Predicted labels not found in the zone map |
| Duplicate waypoints | Repeated semantic destinations |
| Forbidden violations | Predicted waypoints in forbidden semantic zones |
| Missing required | Required waypoints omitted from the plan |
| Execution ready | True if no validation issue blocks execution |

---

## Scientific Contribution

The upgraded C19 contribution is not simply:

> Parse natural language into waypoints.

It is stronger:

> Evaluate whether language-generated missions are correctly ordered, semantically grounded, free from forbidden-zone violations, and ready for execution.

This makes language planning auditable instead of only convenient.

---

## Integration

- **Uses:** C17 topological semantic maps for zone grounding
- **Uses:** C10 ethical constraints for forbidden/private areas
- **Combines with:** C11 VLM navigation for visually grounded goals
- **Explained by:** C20 failure explainer when parsing or validation fails
- **Protected by:** C18 formal safety shields during execution

Recommended runtime interface:

```text
mission_plan = {
    raw_instruction,
    waypoints,
    metric_waypoints,
    confidence,
    validation_report
}
```

---

## Limitations

- The benchmark uses deterministic offline fallback for reproducibility.
- Real LLM performance should be evaluated using paraphrases, multilingual commands, and adversarial instructions.
- Human time savings are not measured yet.
- Language ambiguity is represented indirectly through plan validation failures.
- Mission repair is not yet implemented.

---

## Next Research Step

The strongest extension is constraint-aware mission repair:

```text
parsed mission
      ↓
validator detects issue
      ↓
repair or ask human
      ↓
confirmed executable plan
```

This would make C19 robust to ambiguous instructions, forbidden areas, and missing waypoints.

---

## Conclusion

Contribution 19 establishes the language-to-mission layer of DynNav.

The upgraded version makes the module stronger by validating whether parsed missions are correct, grounded, and execution-ready.

[C19 experimental scope and outstanding checks](../../docs/RESEARCH_PROGRESS_MATRIX.md#c19)

[Experimental results and limitations](../../docs/PHASE2_RESULTS.md)

## Independent real-image instruction grounding candidate

[NaviTrace](https://huggingface.co/datasets/leggedrobotics/navitrace) supplies expert image-space instructions and traces. [Country-disjoint endpoint baseline](../../.github/workflows/real-navitrace-grounding.yml) pending execution; not deployed LLM or metric waypoint navigation.

### Actual independent NaviTrace result

[Original run and result artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49662933558/artifacts/16938532874): 502 public validation scenarios, 276 suitable wheeled-robot scenarios across 11 country groups. Mean normalized image-space endpoint errors: training mean 0.23895, text-only 0.32983, image-only 0.30634, image+text 0.32683. Lower is better; all retrieval methods underperformed the mean. Retain the negative result and geographic imbalance (168/276 Switzerland). [Verified report](../../evidence/navitrace_verified_grounding_2026-12-16.json). No VLM/LLM efficacy, metric or physical navigation claim.

---

## Navigation

- [DynNav project root](../../README.md)
- [Parent directory guide](../README.md)
