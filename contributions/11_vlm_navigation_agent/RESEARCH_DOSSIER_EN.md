# Contribution 11 — VLM Navigation Agent with Goal Validation

## Authentic recorded-data and ROS 2 evidence

- **Recorded source:** [R2R annotations; licensed RGB required](https://bringmeaspoon.org/).
- **Evaluation:** Replay actual human language annotations; prior separate CLIP marker pilot on simulated RGB.
- **Retained evidence:** [report](../../evidence/c11_r2r_annotation_context_2026-12-10.json) · [replay workflow](../../.github/workflows/c11-recorded-r2r.yml).
- **Open scientific gate:** R2R text is not VLM input; licensed paired images and visual goal truth required.
- **Boundary:** Recorded-data replay and generated Gazebo observations are separate; neither is a new physical DynNav trial.

<!-- dynnav-research-video:start -->
### Dedicated ROS 2 / Gazebo recording

![C11 original simulation excerpt](robot/research_video.gif)

[Full MP4, metadata and experiment artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49654238684/artifacts/16934918474) · [Video provenance](robot/research_video.json)

Scope: scoped experiment; exit 0 (execution only). Original simulation footage, not a physical robot or proof of efficacy.
<!-- dynnav-research-video:end -->


## Recorded Gazebo motion · C11

![C11 Gazebo](robot/rendered.gif)

### What was implemented and measured — Iris

| Stage | Evidence |
|---|---|
| Method | Fit a logistic head on frozen CLIP ViT-B/32 image/prompt features and yaw/speed; use marker-related visual feedback. |
| Execution and result | 16/16 held-out marker appearances classified; scoped motion error 0.04390 m. |
| Limitations | Marker visibility, not open-world visual goal grounding; correlated frames. |

**Files:** [execution code](../../scripts/rendered_fleet/visual_probe.py) · [measured report](../../scripts/rendered_fleet/visual_probe.json) · [run 49317507388](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49317507388) · [SDF](robot/model.sdf) · [docs](docs/) · [experiments](experiments/) · [results](results/) · [tests](tests/).

**Data and reproduction:** [c11_r2r_annotation_context_2026-12-10.json](../../evidence/c11_r2r_annotation_context_2026-12-10.json) · [c11_touchdown_text_baseline_2026-12-10.json](../../evidence/c11_touchdown_text_baseline_2026-12-10.json). [Run the fleet](../../robots/README.md#run-one-or-more-robots) · [verify the recordings](../../scripts/rendered_fleet/extract_verified.py). The GIF contains five original frames from motion commissioning, not a video of the separate algorithm-specific mission. Full validation remains open.


Independent verification of all 5 original frames, SHA-256 digests and MCAP messages: [fleet verification report](../../robots/rendered_verification_49300308130.json). Rendering evidence does not certify a complete research mission or physical robot.

Measured scoped feedback gate: terminal error 0.04390 m ([artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49317507388/artifacts/16768588170)). Scope: Frozen CLIP marker visibility feedback; not general VLM navigation.

Five observed camera frames. Motion commissioning recorded rgb × 17, depth × 17. The shared batch MCAP contains 4147 messages. This simulation checks motion and sensors only.

[Frame](robot/rendered.png) · [Trajectory](robot/rendered.csv) · [Metadata](robot/rendered.json) · [ROS bag](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49300308130/artifacts/16757622792)

### Actual Gazebo Harmonic rendering and ROS bag — 2026-12-14

![Iris actual Gazebo overhead camera frame](robot/gazebo_scene.png)

**PASS — rendered sensor commissioning.** Sensor counts during the motion check: rgb: 16, depth: 16. MCAP bag: 3235 messages for the batch. The PNG is from an independent simulator observer camera, with SHA-256 verified on decoded bytes. Not a physical robot photograph or validation of the full autonomous mission.

[Image and sensor provenance](robot/gazebo_rendered_evidence.json) · [ROS bag and full artifacts](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49299634657/artifacts/16757656729)


## Iris — dedicated C11 research robot

![Iris robot design and intended function](robot/overview.svg)

**Intended mission:** Ground a visual navigation goal. Sensors: imu, rgb, depth. Dedicated Gazebo model and ROS 2 topics `/model/c11/...`.

[Robot architecture, operation and limits](robot/README.md) · [SDF](robot/model.sdf) · [ROS 2/Gazebo runs and trajectory artifacts](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/research-robot-fleet.yml).

The image is a design schematic. Initial commissioning measures simulator motion and messages, not validation of the intended mission or a physical robot.

### Measured ROS 2 / Gazebo execution — 2026-12-14

![Measured Iris trajectory and speed](robot/measured_commissioning.svg)

**PASS — motion commissioning:** displacement 0.642 m, 101 world pose samples, 101 wheel odometry messages and 108 IMU messages. This is executed simulation, not physical robot data. The motion check does not establish contribution mission efficacy.

[Measured JSON](robot/measured_commissioning.json) · [Raw run artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965/artifacts/16753534888)



## Latest authentic-data audit — 2026-12-10

Two complete pinned author Touchdown JSONL splits (CC BY 4.0). Fit ridge predictors on dev, score on test: route transitions and normalized spatial target click. No route-ID overlap, explicit panorama overlap subsets, source blob checks and per-route numerical results. No real images consumed, no VLM inference, C11 goal validator, physical navigation or official VLN success metrics. Standalone CLI/CI pending. Raw instructions not redistributed. [PR #318](https://github.com/panagiotagrosdouli/DynNav/pull/318)

Remaining gate: Acquire licensed RGB and goal labels; run identified VLM and report grounding and rejection accuracy.

Historical synthetic tests remain software controls. Current full CI and physical efficacy are not established. [Repository-wide audit](../../docs/AUTHENTIC_DATA_REPO_AUDIT_2026-12-10.md).


[Ελληνικά](README_GR.md)

## Authentic data — 2026-12-10 update

**Research objective:** Ground vision-language goals in safe navigable observations.

**Evidence status:** Interface/goal checks are not proof of actual model inference on real images.

**Next scientific gate:** Acquire licensed RGB and goal labels; run identified VLM and report grounding and rejection accuracy.

Offline observations do not establish physical robot execution. Synthetic studies remain historical/software controls, not authentic-data acceptance evidence. [Repository-wide plan](../../docs/AUTHENTIC_DATA_TRANSITION.md).


[![Module](https://img.shields.io/badge/Module-11-purple)](.) [![Type](https://img.shields.io/badge/Type-Perception%20%2F%20VLM-blue)](.) [![Status](https://img.shields.io/badge/Status-Core%20Upgraded-brightgreen)](.)

> **Executed C11 integration verification:** [VLM_TRANSPORT_VALIDATION_EVIDENCE.md](VLM_TRANSPORT_VALIDATION_EVIDENCE.md) reports 21 passed tests, actual local HTTP/JPEG request transport (Ollama and OpenAI-compatible schemas), strict live semantic goal gating, and source-level repairs. The HTTP server used deterministic **mock replies**, not a trained VLM. No C11 physical robot motion is claimed.

## Plain-language summary

A Vision-Language Model can help a robot understand what it sees, but the robot should not blindly execute every VLM suggestion.

Contribution 11 uses a VLM as a high-level semantic navigation agent. The VLM looks at an RGB frame and proposes a semantic goal such as:

```json
{"region": "corridor", "goal": "go forward", "confidence": 0.85, "pixel_u": 320, "pixel_v": 240}
```

The upgraded version adds a validation layer before the semantic goal reaches the navigation planner.

The key idea is:

> VLM outputs should be treated as uncertain semantic proposals, not direct robot commands.

---

## Research Question

> **RQ11:** Can a foundation Vision-Language Model support semantic navigation while remaining safe against hallucinated or unreliable goals?

This contribution studies:

- VLM-based semantic goal generation,
- JSON goal parsing,
- pixel-to-metric waypoint projection,
- confidence filtering,
- semantic validation,
- human-confirmation fallback,
- hallucination-aware planner gating.

---

## Conceptual Pipeline

```text
RGB frame
      ↓
VLM semantic interpretation
      ↓
JSON goal proposal
      ↓
goal validation
      ↓
accept / reject / ask human
      ↓
metric waypoint and planner
```

---

## Existing Planner

The existing `VLMNavigationPlanner` sends an image to a local or cloud VLM endpoint and parses a structured semantic goal.

It supports:

- local Ollama / LLaVA-style endpoints,
- OpenAI-compatible VLM endpoints,
- semantic region labels,
- confidence scores,
- pixel hints,
- depth-based waypoint projection.

---

## New Upgrade Added

C11 now includes:

```text
vlm_goal_validator.py
```

This module validates VLM goals using:

- confidence threshold,
- allowed semantic regions,
- forbidden semantic words,
- pixel bounds,
- maximum waypoint distance,
- accept / reject / ask-human decision.

This prevents unsafe behaviour such as:

- executing a low-confidence instruction,
- navigating to a hallucinated region,
- following a pixel outside the image,
- accepting a waypoint that is implausibly far away,
- entering a restricted or private semantic region.

---

## Files

```text
11_vlm_navigation_agent/
├── README.md
├── vlm_planner.py
├── vlm_goal_validator.py
├── docs/
│   └── SCIENTIFIC_UPGRADE.md
├── experiments/
│   ├── eval_vlm_planner.py
│   └── eval_vlm_goal_validation.py
└── results/
    ├── vlm_eval.csv
    └── c11_vlm_goal_validation.csv
```

---

## Quick Start

Run the existing offline VLM planner evaluation:

```bash
python contributions/11_vlm_navigation_agent/experiments/eval_vlm_planner.py \
    --n_frames 20 \
    --out_csv contributions/11_vlm_navigation_agent/results/vlm_eval.csv
```

Run the new VLM goal-validation benchmark:

```bash
python contributions/11_vlm_navigation_agent/experiments/eval_vlm_goal_validation.py
```

This generates:

```text
contributions/11_vlm_navigation_agent/results/c11_vlm_goal_validation.csv
```

---

## Benchmark Scenarios

| Scenario | Expected decision |
|---|---|
| valid corridor goal | accept |
| low-confidence goal | ask human or reject |
| hallucinated region | ask human or reject |
| out-of-frame pixel | reject |
| far waypoint | reject |
| forbidden semantics | ask human or reject |

---

## Scientific Contribution

The upgraded C11 contribution is not simply:

> Use a VLM to choose a navigation goal.

It is stronger:

> Use a VLM as a semantic proposal generator and validate its output before allowing it to influence navigation.

This is important because foundation models can hallucinate, misground visual concepts, or produce overconfident but unsafe commands.

---

## Integration

- **Uses:** C10 human-aware ethics for forbidden/private regions
- **Feeds into:** A* planner and C17 topological semantic maps
- **Combines with:** C19 LLM mission planner for language-to-goal decomposition
- **Explained by:** C20 failure explainer when a VLM goal is rejected
- **Can trigger:** C05 safe mode or human confirmation when validation fails

Recommended runtime interface:

```text
vlm_output = {
    region,
    goal,
    confidence,
    pixel_hint,
    metric_waypoint,
    validation_decision
}
```

---

## Production Upgrade

Local VLM example:

```python
config = VLMPlannerConfig(
    model_name="llava-1.6",
    api_endpoint="http://localhost:11434/api/chat"
)
```

Cloud VLM example:

```python
config = VLMPlannerConfig(
    model_name="gpt-4-vision-preview",
    api_endpoint="https://api.openai.com/v1/chat/completions"
)
```

For real robot deployment, the validation layer should remain active even when using a stronger VLM.

---

## Limitations

- The validator is rule-based and cannot prove semantic correctness.
- Allowed and forbidden semantic regions are hand-defined.
- Pixel validity does not guarantee correct object grounding.
- Depth back-projection currently uses a simplified camera model.
- Real deployment should use calibrated camera intrinsics and temporal consistency over multiple frames.

---

## Next Research Step

The strongest extension is temporal semantic consistency:

```text
single-frame VLM proposal
      ↓
multi-frame semantic agreement
      ↓
validated semantic waypoint
```

This would reduce hallucinated goals by requiring stable VLM evidence across time.

---

## Conclusion

Contribution 11 establishes the foundation-model semantic navigation layer of DynNav.

The upgraded version makes this layer safer by validating VLM outputs before they are passed to downstream planners.

[C11 experimental scope and outstanding checks](../../docs/RESEARCH_PROGRESS_MATRIX.md#c11)

[Experimental results and limitations](../../docs/PHASE2_RESULTS.md)

## Independent real-image grounding candidate

[NaviTrace public validation](https://huggingface.co/datasets/leggedrobotics/navitrace) has real images and expert annotations. [New country-disjoint endpoint baseline](../../.github/workflows/real-navitrace-grounding.yml) uses no hidden test labels. Pending execution; no VLM or metric navigation validation claim.

### Actual independent NaviTrace result

[Original run and result artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49662933558/artifacts/16938532874): 502 public validation scenarios, 276 suitable wheeled-robot scenarios across 11 country groups. Mean normalized image-space endpoint errors: training mean 0.23895, text-only 0.32983, image-only 0.30634, image+text 0.32683. Lower is better; all retrieval methods underperformed the mean. Retain the negative result and geographic imbalance (168/276 Switzerland). [Verified report](../../evidence/navitrace_verified_grounding_2026-12-16.json). No VLM/LLM efficacy, metric or physical navigation claim.
