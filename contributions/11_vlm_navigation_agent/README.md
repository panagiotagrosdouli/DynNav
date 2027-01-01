<h1 align="center">Iris · C11</h1>
<p align="center"><strong>Vision-Language Navigation and Goal Validation</strong></p>
<p align="center">DynNav · Panagiota Grosdouli</p>
<p align="center"><a href="README_GR.md">Ελληνικά</a> · <a href="robot/README.md">Iris</a> · <a href="RESEARCH_DOSSIER_EN.md">Research dossier</a></p>

<p align="center"><img src="robot/research_video.gif" width="720" alt="Iris simulation recording"></p>

*Recorded simulation, not physical validation.* [Provenance](robot/research_video.json)

<!-- replicated-study:start -->
**Replicated simulation test: supported.** Goal validation separates good from bad simulated goals better than confidence alone.

Balanced accuracy of accepting goals (higher is better): 0.865 against 0.595 for the baseline (confidence threshold); difference 0.27 [0.265, 0.275], 95% CI, 200 paired units. [Protocol, limits and all results](../../research_experiments/replicated/README.md).
<!-- replicated-study:end -->

**Follow-up: a room map stops goals in the wrong room.** The validator can now ask a map whether the waypoint lies in the room that was named. With an imperfect map, wrong-room goals accepted fall from 68% to 2%. The price is caution: good goals accepted without asking a person fall from 87% to 69%. Balanced accuracy therefore rises only from 0.822 to 0.839, below the 0.02 set in advance as useful (200 simulated runs). [Method and limits](../../research_experiments/followup/README.md#c11-room-check).

## Authentic recorded-data and ROS 2 evidence

- **Recorded source:** [Room-to-Room (R2R) annotations](https://bringmeaspoon.org/).
- **Evaluation:** Logistic head on frozen CLIP ViT-B/32 features; 16/16 marker appearances classified; terminal error 0.04390 m.
- **Retained evidence:** [R2R context report](../../evidence/c11_r2r_annotation_context_2026-12-10.json) · [Visual probe report](../../scripts/rendered_fleet/visual_probe.json).
- **Open scientific gate:** Licensed paired RGB imagery, scene-disjoint evaluation and visual goal ground truth required.
- **Boundary:** Correlated frames prevent interpreting the marker result as independent scene-level generalization.

<!-- dynnav-research-video:start -->
### Dedicated ROS 2 / Gazebo recording

![C11 original simulation excerpt](robot/research_video.gif)

[Full MP4, metadata and experiment artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/52960551589/artifacts/18328591369) · [Video provenance](robot/research_video.json)

Scope: scoped experiment; exit 0 (execution only). Original simulation footage, not a physical robot or proof of efficacy.
<!-- dynnav-research-video:end -->

## Recorded Gazebo motion · C11

### What was implemented and measured — Iris

| Stage | Evidence |
|---|---|
| Method | CLIP ViT-B/32 image + prompt features; logistic goal-validation head p = σ(w^T z + b); VLMPlanner generates SemanticGoal from camera frame |
| Execution and result | 16/16 marker appearances classified; terminal error 0.04390 m |
| Limitations | Correlated frames; not independent scene-level generalization |

**Files:** [vlm_goal_validator.py](vlm_goal_validator.py) · [vlm_planner.py](vlm_planner.py) · [experiments](experiments/) · [tests](tests/).

**Data and reproduction:** [c11_r2r_annotation_context_2026-12-10.json](../../evidence/c11_r2r_annotation_context_2026-12-10.json).

## Iris — dedicated C11 research robot

![Iris robot design and intended function](robot/overview.svg)

**Intended mission:** Parse visual observations and language goals; validate navigation goals from camera and semantic descriptions.

| Engineering schematic | Measured simulated motion |
|:---:|:---:|
| ![Iris](robot/overview.svg) | ![Trajectory](robot/measured_commissioning.svg) |

[Robot architecture, operation and limits](robot/README.md) · [Fleet guide](../../robots/README.md).

[Ελληνικά](README_GR.md)

## Plain-language summary

Classical navigation planners receive goals as metric coordinates. In real-world deployments, a human operator may specify goals linguistically: "navigate to the exit door on the left" or "go to the room with the blue chair". Translating such descriptions into metric waypoints requires both visual and language understanding.

Contribution 11 uses a Vision-Language Model as a semantic planner. The VLM interprets camera frames and natural language descriptions to identify goal regions, estimate pixel centroids, and translate them into approximate metric waypoints for the downstream A* planner.

A separate goal-validation module uses frozen CLIP features to score whether the current view matches the described goal. This provides a lightweight, model-agnostic goal-reaching criterion that does not require a full VLM at runtime.

---

## Research Question

> **RQ11:** Can a Vision-Language Model replace hand-crafted semantic labelling and provide reliable goal specification and validation in unknown environments?

This contribution studies:

- vision-language goal specification,
- CLIP-based goal-validation scoring,
- logistic goal-validation head on frozen VLM features,
- semantic goal generation from camera frames,
- VLM-to-metric waypoint translation,
- confidence-based waypoint rejection,
- open-world visual goal grounding.

---

## Conceptual Pipeline

```text
camera frame + language description
        ↓
VLMPlanner (vlm_planner.py)
  → query VLM API (LLaVA / GPT-4V / local model)
  → parse SemanticGoal: description, region_label, confidence, pixel_hint
  → project pixel_hint → metric_waypoint (via /map_metadata)
        ↓
GoalValidator (vlm_goal_validator.py)
  → encode (image, prompt) with CLIP ViT-B/32
  → logistic head p = σ(w^T z + b)
  → GoalDecision: reached / not_reached / uncertain
        ↓
A* planner (metric_waypoint as goal)
        ↓
GoalValidationReport: confidence, region_label, reached_flag
```

---

## Existing Components

| Class / Function | File | Purpose |
|---|---|---|
| `SemanticGoal` | `vlm_planner.py` | Goal produced by VLM: description, region, confidence, pixel hint, metric waypoint |
| `VLMPlannerConfig` | `vlm_planner.py` | Model name, API endpoint, confidence threshold, image resize |
| `VLMPlanner` | `vlm_planner.py` | Queries VLM API and returns `SemanticGoal` |
| `GoalDecision` | `vlm_goal_validator.py` | Enum: REACHED / NOT_REACHED / UNCERTAIN |
| `ValidationConfig` | `vlm_goal_validator.py` | CLIP model, confidence thresholds |
| `GoalValidationReport` | `vlm_goal_validator.py` | Validation outcome with confidence and reasoning |
| `validate_vlm_goal` | `vlm_goal_validator.py` | Top-level validation function |

---

## Files

```text
11_vlm_navigation_agent/
├── README.md
├── vlm_goal_validator.py
├── vlm_planner.py
├── docs/
├── experiments/
├── results/
├── robot/
└── tests/
```

---

## Quick Start

```bash
# Run VLM goal validation probe
python scripts/rendered_fleet/visual_probe.py

# Run experiments
python contributions/11_vlm_navigation_agent/experiments/eval_vlm_goals.py
```

---

## Metrics

| Metric | Meaning |
|---|---|
| Goal classification accuracy | Fraction of goal images correctly classified as reached |
| Confidence score | CLIP logistic head output p ∈ [0, 1] |
| Terminal error | Distance from final robot position to metric goal |
| Region label accuracy | Whether predicted region label matches ground truth |
| Waypoint translation error | Distance between VLM-predicted and reference metric waypoint |

---

## Scientific Contribution

The C11 contribution is not simply:

> Use a VLM to describe what the robot sees.

It is stronger:

> Use a VLM to generate metric-grounded waypoints from language descriptions, and use a lightweight CLIP-based validation head to confirm goal arrival — bridging the gap between language-level goals and metric-level navigation without a full semantic map.

The frozen CLIP features allow goal validation without fine-tuning, making the approach deployable with any navigation stack that provides a camera feed.

---

## Integration

- **Feeds into:** C10 ethical navigation for language-driven goal specification
- **Uses:** C03 belief-risk A* as the downstream metric planner
- **Can augment:** C07 next-best-view by using VLM to identify information-rich viewpoints
- **Can combine with:** C13 latent world model for imagined semantic trajectories
- **Informed by:** C04 returnability to validate that VLM-specified goals are reachable

Recommended runtime interface:

```text
vlm_output = {
    semantic_goal: SemanticGoal,
    validation: GoalValidationReport,
    metric_waypoint: (x, y),
    confidence: float,
    region_label: str
}
```

---

## Limitations

- The VLM API requires an external model (LLaVA via Ollama or GPT-4V); no local stub is included.
- CLIP goal validation uses a logistic head on frozen features; performance on novel scene types is unknown.
- 16/16 marker classification uses correlated video frames from the same scene.
- R2R annotations provide language context but are not paired with images for training.
- Independent scene-disjoint evaluation with licensed RGB imagery remains an open gate.
- Physical Iris trials are not established.

---

## Next Research Step

The strongest extension is embodied language-goal navigation:

```text
language goal instruction
      ↓
VLMPlanner → candidate waypoints
      ↓
C04 returnability filter (keep only reachable waypoints)
      ↓
C03 belief-risk planner → execute safest path to waypoint
      ↓
GoalValidator → confirm arrival or replan
```

This would connect C11 directly to C04 returnability and C03 belief-risk planning, creating a fully integrated language-driven safe navigation loop.

---

## Conclusion

Contribution 11 bridges natural language goal specification and metric navigation by using a VLM as a semantic planner and a frozen CLIP head as a goal-validation oracle.

The two-module design separates goal generation (VLMPlanner) from goal confirmation (GoalValidator), allowing each to be replaced or upgraded independently as better models become available.

[Research dossier](RESEARCH_DOSSIER_EN.md) · [R2R evidence](../../evidence/c11_r2r_annotation_context_2026-12-10.json)

## Dataset programme — retained audit

- official source: <https://bringmeaspoon.org/>
- remaining gate: R2R text is not VLM input; licensed paired images and visual goal truth required.

## Historical audit — 2026-12-10

Ground vision-language goals in safe navigable observations.

Interface/goal checks are not proof of actual model inference on real images.

Acquire licensed RGB and goal labels; run identified VLM and report grounding and rejection accuracy.

---

## Navigation

- [DynNav project root](../../README.md)
- [Parent directory guide](../README.md)
