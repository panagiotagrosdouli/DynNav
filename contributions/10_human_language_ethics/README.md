# C10 · Agora — Human-Aware and Ethics-Guided Navigation

[Ελληνικά](README_GR.md) · [Research portfolio](../README.md) · [Agora platform](robot/README.md)

## Research at a glance

C10 investigates how human-context observations and predefined normative preferences can inform navigation decisions.

| Evidence | Interpretation |
|---|---|
| EWAP and NavWareSet | Offline pedestrian trajectory and proximity evaluation |
| Gazebo perception mission | Fixed safer preference with LiDAR feedback; terminal error 0.04038 m |
| Live language interpretation | Not validated by the fixed-preference experiment |
| Human interaction and ethical policy | Independent consented evaluation remains open |

Geometric proximity is not a complete measure of human comfort or ethical acceptability. Separate perception accuracy, language grounding, policy compliance and human-interaction outcomes when evaluating this contribution.

## Authentic recorded-data and ROS 2 evidence

- **Recorded source:** [EWAP + NavWareSet](https://anr-navware.github.io/navwareset/).
- **Evaluation:** Recorded pedestrian trajectories/context; evaluate proximity and ethical policy separately.
- **Retained evidence:** [report](../../evidence/c10_ewap_pedestrian_context_2026-12-10.json) · [replay workflow](../../.github/workflows/c10-recorded-ewap.yml).
- **Open scientific gate:** Independent consented human-interaction policy and ethical annotations needed.
- **Boundary:** Recorded-data replay and generated Gazebo observations are separate; neither is a new physical DynNav trial.

<!-- dynnav-research-video:start -->
### Dedicated ROS 2 / Gazebo recording

![C10 original simulation excerpt](robot/research_video.gif)

[Full MP4, metadata and experiment artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49654238684/artifacts/16935210852) · [Video provenance](robot/research_video.json)

Scope: scoped experiment; exit 0 (execution only). Original simulation footage, not a physical robot or proof of efficacy.
<!-- dynnav-research-video:end -->


## Recorded Gazebo motion · C10

![C10 Gazebo](robot/rendered.gif)

### What was implemented and measured — Agora

| Stage | Evidence |
|---|---|
| Method | Use a fixed language-derived safer preference with live LiDAR proximity to modify motion; recorded human context is assessed separately. |
| Execution and result | Terminal error 0.04038 m in the scoped perception mission. |
| Limitations | No pedestrian tracking or validated human–robot ethical policy. |

**Files:** [execution code](../../scripts/rendered_fleet/sensor_missions.py) · [measured report](../../docs/PHASE2_RESULTS.md) · [run 49317507388](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49317507388) · [SDF](robot/model.sdf) · [code](code/) · [demos](demos/) · [docs](docs/) · [experiments](experiments/) · [results](results/) · [tests](tests/).

**Data and reproduction:** [c10_ewap_pedestrian_context_2026-12-10.json](../../evidence/c10_ewap_pedestrian_context_2026-12-10.json) · [c10_navwareset_proximity_2026-12-10.json](../../evidence/c10_navwareset_proximity_2026-12-10.json). [Run the fleet](../../robots/README.md#run-one-or-more-robots) · [verify the recordings](../../scripts/rendered_fleet/extract_verified.py). The GIF contains five original frames from motion commissioning, not a video of the separate algorithm-specific mission. Full validation remains open.


Independent verification of all 5 original frames, SHA-256 digests and MCAP messages: [fleet verification report](../../robots/rendered_verification_49300308130.json). Rendering evidence does not certify a complete research mission or physical robot.

Measured scoped feedback gate: terminal error 0.04038 m ([artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49317507388/artifacts/16768972577)). Scope: LiDAR response conditioned on fixed safer preference; no live language/ethics validation.

Five observed camera frames. Motion commissioning recorded scan × 28, rgb × 16. The shared batch MCAP contains 4147 messages. This simulation checks motion and sensors only.

[Frame](robot/rendered.png) · [Trajectory](robot/rendered.csv) · [Metadata](robot/rendered.json) · [ROS bag](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49300308130/artifacts/16757622792)

## Agora — dedicated C10 research robot

![Agora robot design and intended function](robot/overview.svg)

**Intended mission:** Navigate around human zones. Sensors: imu, lidar, rgb. Dedicated Gazebo model and ROS 2 topics `/model/c10/...`.

[Robot architecture, operation and limits](robot/README.md) · [SDF](robot/model.sdf) · [ROS 2/Gazebo runs and trajectory artifacts](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/research-robot-fleet.yml).

The image is a design schematic. Initial commissioning measures simulator motion and messages, not validation of the intended mission or a physical robot.

### Measured ROS 2 / Gazebo execution — 2026-12-14

![Measured Agora trajectory and speed](robot/measured_commissioning.svg)

**PASS — motion commissioning:** displacement 0.595 m, 101 world pose samples, 101 wheel odometry messages and 108 IMU messages. This is executed simulation, not physical robot data. The motion check does not establish contribution mission efficacy.

[Measured JSON](robot/measured_commissioning.json) · [Raw run artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965/artifacts/16753534888)



## Latest authentic-data audit — 2026-12-10

Author-provided pinned NavWareSet tutorial scene 13 CSV: physical Toyota HSR and five annotated participants in circular crossing, non-social experiment condition. Compare current nearest distance and relative-velocity prediction of minimum sampled distance across 1 and 2 s windows. Aggregate and per-origin metrics, source identity checks. One scene only, no comfort or ethical labels, no language or original C10 execution, no hardware intervention. Original terms, calibration and CLI/CI pending. [PR #317](https://github.com/panagiotagrosdouli/DynNav/pull/317)

Remaining gate: Use licensed or consented human-motion/instruction data, independent annotations and appropriate approval.

Historical synthetic tests remain software controls. Current full CI and physical efficacy are not established. [Repository-wide audit](../../docs/AUTHENTIC_DATA_REPO_AUDIT_2026-12-10.md).


[Ελληνικά](README_GR.md)

## Authentic data — 2026-12-10 update

**Research objective:** Validate human instructions and human-aware navigation constraints.

**Evidence status:** Guard tests do not establish real human-subject validation.

**Next scientific gate:** Use licensed or consented human-motion/instruction data, independent annotations and appropriate approval.

Offline observations do not establish physical robot execution. Synthetic studies remain historical/software controls, not authentic-data acceptance evidence. [Repository-wide plan](../../docs/AUTHENTIC_DATA_TRANSITION.md).


[![Module](https://img.shields.io/badge/Module-10-purple)](.) [![Type](https://img.shields.io/badge/Type-HRI%20%2F%20Ethics-blue)](.) [![Status](https://img.shields.io/badge/Status-Core%20Upgraded-brightgreen)](.)

> **C10 strict input and operator-approval verification:** [HUMAN_ETHICS_FAILCLOSED_REPORT.md](HUMAN_ETHICS_FAILCLOSED_REPORT.md) documents the correction of nonfinite human-distance handling, unknown zones and low-confidence cases that previously could permit motion while awaiting human confirmation. These are software-policy controls, **not proof of safe physical human-robot interaction**.

## Plain-language summary

A robot should not treat every physically reachable path as acceptable.

It must also consider:

```text
Is this area private or restricted?
Is a human nearby?
Should the robot slow down or announce itself?
Is the operator confident enough to allow autonomy?
Is the language instruction clear enough to execute safely?
```

Contribution 10 adds a human-aware and ethics-guided policy layer for navigation. The upgraded version converts ethical zones, human proximity, operator trust, and language confidence into concrete planner actions.

---

## Research Question

> **RQ10:** Can autonomous navigation incorporate human preferences, operator trust, and ethical constraints in a transparent and auditable way?

This contribution studies:

- hard no-go zones,
- soft ethical zones,
- slow zones,
- announcement zones,
- human proximity adaptation,
- operator trust,
- language ambiguity,
- autonomy-level modulation.

---

## Motivation

A classical planner may find a path that is collision-free and short, but still unacceptable.

Examples:

- the path crosses a private area,
- the robot moves too fast near humans,
- an instruction is ambiguous,
- the operator does not trust the robot enough for full autonomy,
- the robot should announce itself before entering a shared space,
- a path is technically possible but socially inappropriate.

C10 makes these concerns explicit planner inputs.

---

## Conceptual Pipeline

```text
ethical zones + human proximity + operator trust + language confidence
      ↓
human-ethics policy
      ↓
planner action + speed limit + autonomy level + explanation
      ↓
execution, safe-mode trigger, or operator confirmation
```

---

## Ethical Zone Types

| Zone Type | Behaviour |
|---|---|
| `no_go` | Hard constraint: path is blocked |
| `slow_zone` | Reduce maximum velocity |
| `announce` | Announce robot presence and proceed cautiously |
| `avoid_if_possible` | Soft penalty in cost function |
| `none` | No ethical zone constraint |

---

## Planner Actions

| Action | Meaning |
|---|---|
| `NORMAL` | Proceed normally |
| `SLOW_DOWN` | Reduce speed and increase caution |
| `ANNOUNCE_AND_SLOW` | Announce presence and proceed slowly |
| `AVOID_ZONE` | Add penalty and avoid unless necessary |
| `BLOCK_PATH` | Reject the path |
| `ASK_OPERATOR` | Request human confirmation before continuing |

---

## Files

```text
10_human_language_ethics/
├── README.md
├── code/
│   └── human_ethics_policy.py
├── docs/
│   └── SCIENTIFIC_UPGRADE.md
├── experiments/
│   └── eval_human_ethics_policy.py
└── results/
    └── c10_human_ethics_policy.csv       # generated by the new benchmark

ethical_zones.json                        # optional zone definitions at repo root
```

---

## Quick Start

Run the human-ethics policy benchmark:

```bash
python contributions/10_human_language_ethics/experiments/eval_human_ethics_policy.py
```

This generates:

```text
contributions/10_human_language_ethics/results/c10_human_ethics_policy.csv
```

---

## New Benchmark

The benchmark evaluates scenarios such as:

| Scenario | Expected behaviour |
|---|---|
| normal corridor | normal navigation |
| human nearby | slow down |
| personal space | strong slowdown |
| no-go zone | block path |
| slow zone | enforce low speed |
| announce zone | announce and slow |
| low operator trust | ask operator |
| ambiguous language | ask operator |
| soft ethical zone | avoid if possible |

---

## Scientific Contribution

The upgraded C10 contribution is not simply:

> Add ethical zones to a map.

It is stronger:

> Convert human-aware and ethical context into explicit, auditable planner actions with speed limits, autonomy levels, path blocking, announcement requirements, and operator confirmation.

This makes C10 a bridge between HRI requirements and navigation behaviour.

---

## Integration

- **Triggers:** C05 safe mode when human-aware risk becomes high
- **Constrains:** C03 risk-aware planning with ethical costs
- **Constrains:** C07 next-best-view exploration near human or private areas
- **Extended by:** C11 VLM navigation agent for visual human detection
- **Extended by:** C17 topological semantic maps for semantic zone grounding
- **Extended by:** C19 LLM mission planner for natural language instructions
- **Extended by:** C20 failure explainer for human-readable reports

Recommended runtime interface:

```text
human_ethics_input = {
    zone_type,
    distance_to_human,
    operator_trust,
    language_confidence,
    requested_autonomy
}
```

---

## Limitations

- The policy is rule-based and interpretable, not learned from human feedback.
- Human detection reliability is assumed.
- Ethical zone definitions are simplified.
- Real deployment should account for local policy, privacy requirements, social norms, and institutional rules.
- Language confidence is represented as a scalar; real language grounding requires richer ambiguity detection.

---

## Next Research Step

The strongest extension is preference learning under hard ethical constraints:

```text
human feedback → preference model → planner cost / constraints
```

This would allow the robot to adapt to specific operators and environments while preserving hard no-go and safety rules.

---

## Conclusion

Contribution 10 establishes the human-aware and ethics-guided navigation layer of DynNav.

The upgraded version makes this layer actionable by translating human and ethical context into concrete planner decisions.

[C10 experimental scope and outstanding checks](../../docs/RESEARCH_PROGRESS_MATRIX.md#c10)

[Experimental results and limitations](../../docs/PHASE2_RESULTS.md)
