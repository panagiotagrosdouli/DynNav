<h1 align="center">Agora · C10</h1>
<p align="center"><strong>Human-Aware and Ethics-Guided Navigation</strong></p>
<p align="center">DynNav · Panagiota Grosdouli</p>
<p align="center"><a href="README_GR.md">Ελληνικά</a> · <a href="robot/README.md">Agora</a> · <a href="RESEARCH_DOSSIER_EN.md">Research dossier</a></p>

<p align="center"><img src="robot/research_video.gif" width="720" alt="Agora simulation recording"></p>

*Recorded simulation, not physical validation.* [Provenance](robot/research_video.json)

<!-- replicated-study:start -->
**Replicated simulation test: supported.** The policy reduces fast driving near people despite distance noise.

Distance driven above 0.3 m/s excess speed within 1.2 m of a person (lower is better): 0.0376 against 0.833 for the baseline (constant speed); difference -0.796 [-0.902, -0.696], 95% CI, 300 paired units. [Protocol, limits and all results](../../research_experiments/replicated/README.md).
<!-- replicated-study:end -->

## Authentic recorded-data and ROS 2 evidence

- **Recorded source:** [EWAP pedestrian dataset](https://www.vision.ee.ethz.ch/en/datasets/) and [NavWareSet](https://anr-navware.github.io/navwareset/).
- **Evaluation:** Offline pedestrian trajectory and proximity evaluation; fixed safer preference with live LiDAR feedback; terminal error 0.04038 m.
- **Retained evidence:** [EWAP report](../../evidence/c10_ewap_pedestrian_context_2026-12-10.json) · [NavWareSet report](../../evidence/c10_navwareset_proximity_2026-12-10.json).
- **Open scientific gate:** Independent consented human-interaction evaluation and ethical annotations needed.
- **Boundary:** Geometric proximity is not equivalent to social acceptance; ethical validation requires human studies.

<!-- dynnav-research-video:start -->
### Dedicated ROS 2 / Gazebo recording

![C10 original simulation excerpt](robot/research_video.gif)

[Full MP4, metadata and experiment artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/52960551589/artifacts/18327064527) · [Video provenance](robot/research_video.json)

Scope: scoped experiment; exit 0 (execution only). Original simulation footage, not a physical robot or proof of efficacy.
<!-- dynnav-research-video:end -->

## Recorded Gazebo motion · C10

### What was implemented and measured — Agora

| Stage | Evidence |
|---|---|
| Method | Ethical risk layer (EthicalRiskPolicy) with human-proximity penalty, private-zone penalty, vulnerable-area penalty; NLP constraint mapper converts language to ethical zones |
| Execution and result | Fixed safer preference active; terminal error 0.04038 m |
| Limitations | Live language grounding not validated; geometric proximity ≠ social acceptance |

**Files:** [code](code/) · [experiments](experiments/) · [tests](tests/) · [SDF](robot/model.sdf).

**Data and reproduction:** [c10_ewap_pedestrian_context_2026-12-10.json](../../evidence/c10_ewap_pedestrian_context_2026-12-10.json).

## Agora — dedicated C10 research robot

![Agora robot design and intended function](robot/overview.svg)

**Intended mission:** Navigate among pedestrians with ethical and human-aware constraints.

| Engineering schematic | Measured simulated motion |
|:---:|:---:|
| ![Agora](robot/overview.svg) | ![Trajectory](robot/measured_commissioning.svg) |

[Robot architecture, operation and limits](robot/README.md) · [Fleet guide](../../robots/README.md).

[Ελληνικά](README_GR.md)

## Plain-language summary

A robot that navigates safely around obstacles may still behave in ethically unacceptable ways: cutting through private zones, approaching vulnerable individuals too closely, or ignoring social norms. Pure geometric obstacle avoidance does not capture these concerns.

Contribution 10 adds an ethical navigation layer to DynNav. The layer assigns additional cost penalties to edges that violate human-aware constraints: proximity to pedestrians, entry into private zones, and passage through vulnerable areas such as children or elderly pedestrians. These penalties are added on top of the base risk cost, steering the planner toward socially acceptable paths.

Language instructions can also be parsed into ethical constraints via a natural language processing mapper, allowing operators to specify norms such as "avoid crowded areas" or "do not pass near the elderly" in natural language.

---

## Research Question

> **RQ10:** Can an ethical risk layer derived from language instructions and pedestrian context improve human-aware navigation without sacrificing path efficiency?

This contribution studies:

- ethical risk quantification (human proximity, private zones, vulnerable areas),
- language-to-constraint mapping (NLP),
- trust dynamics between human operator and robot,
- human-preference wrappers for planner cost functions,
- ethical zone definition and violation detection,
- integration with language-based safety policy.

---

## Conceptual Pipeline

```text
natural language instruction
        ↓
NLPConstraintMapper
        ↓
EthicalZones (private_zone, vulnerable_area, restricted_path)
        ↓
EthicalRiskPolicy
  cost += ethical_weight × (human_proximity_penalty × near_human
                           + private_zone_penalty × in_private_zone
                           + vulnerable_area_penalty × in_vulnerable_area)
        ↓
HumanPreferenceWrapper (adds preference-adjusted cost term)
        ↓
risk-weighted A* planner
        ↓
TrustManager (updates trust based on planner outcomes)
```

---

## Existing Components

| Class / Function | File | Purpose |
|---|---|---|
| `EthicalRiskPolicy` | `ethical_risk_policy.py` | Computes edge-level ethical risk cost |
| `EthicalRiskConfig` | `ethical_risk_policy.py` | Penalty weights: human proximity, private zone, vulnerable area |
| `EthicalDecision` | `ethical_layer.py` | Decision record with scale and language factors |
| `EthicalRiskPolicy` (layer) | `ethical_layer.py` | Applies language-factor scaling to ethical risk |
| `EthicalDemo` | `ethical_demo.py` | End-to-end demo of ethical navigation |
| `EthicalZones` | `ethical_zones.py` | Defines and checks zone membership |
| `HumanAwareRealPlanner` | `human_aware_real_planner.py` | Planner variant with live human-aware cost |
| `HumanEthicsPolicy` | `human_ethics_policy.py` | Combined ethics + human-proximity policy |
| `HumanPreferenceWrapper` | `human_preference_wrapper.py` | Wraps planner with operator-specified preferences |
| `HumanRiskPolicy` | `human_risk_policy.py` | Risk policy based on human context |
| `LanguageSafetyDemo` | `language_safety_demo.py` | Demo of language-driven safety constraints |
| `LanguageSafetyPolicy` | `language_safety_policy.py` | Maps language safety rules to cost function |
| `NLPConstraintMapper` | `nlp_constraint_mapper.py` | Parses natural language into ethical constraints |
| `TrustDynamics` | `trust_dynamics.py` | Models operator trust evolution over time |
| `TrustManager` | `trust_layer.py` | Updates trust state based on outcomes |
| `TrustState` | `trust_layer.py` | Scalar trust value T ∈ [0, 1] |
| `UserPreferences` | `user_preferences.py` | Stores and applies operator-defined navigation preferences |

---

## Files

```text
10_human_language_ethics/
├── README.md
├── code/
│   ├── ethical_layer.py
│   ├── ethical_risk_policy.py
│   ├── ethical_demo.py
│   ├── ethical_zones.py
│   ├── human_aware_real_planner.py
│   ├── human_ethics_policy.py
│   ├── human_preference_wrapper.py
│   ├── human_risk_policy.py
│   ├── language_safety_demo.py
│   ├── language_safety_policy.py
│   ├── nlp_constraint_mapper.py
│   ├── trust_dynamics.py
│   ├── trust_layer.py
│   └── user_preferences.py
├── experiments/
├── results/
├── robot/
└── tests/
```

---

## Quick Start

```bash
# Run ethical navigation demo
python contributions/10_human_language_ethics/code/ethical_demo.py

# Run language safety demo
python contributions/10_human_language_ethics/code/language_safety_demo.py
```

---

## Metrics

| Metric | Meaning |
|---|---|
| Minimum pedestrian clearance | Closest approach distance to any pedestrian |
| Zone violation duration | Total steps spent inside private / restricted zones |
| Mission completion | Whether goal was reached |
| Terminal error | Distance from final position to goal |
| Trust value T | Current operator trust level (0 = no trust, 1 = full trust) |
| Ethical cost contribution | Total ethical penalty accumulated on the executed path |

---

## Scientific Contribution

The C10 contribution is not simply:

> Avoid pedestrians during navigation.

It is stronger:

> Parse natural language instructions into quantified ethical constraints, apply them as a layered cost function on top of physical risk, and model operator trust dynamics that adjust how conservatively the robot responds to future instructions.

The trust dynamics close the loop: a robot that repeatedly violates ethical constraints loses operator trust, which in turn increases ethical risk weights for subsequent missions.

---

## Integration

- **Feeds into:** C05 safe-mode activation when ethical risk exceeds threshold
- **Uses:** C03 belief-risk planning as the base planner
- **Augments:** C04 returnability with ethical zone avoidance on return paths
- **Informed by:** C11 VLM goal validation for language-driven goal specification
- **Can trigger:** C08 IDS monitoring when pedestrian proximity becomes anomalous

Recommended runtime interface:

```text
ethics_output = {
    ethical_risk: float,
    zone_violations: list[str],
    trust_value: float,
    language_constraints: list[str],
    cost_adjustment: float
}
```

---

## Limitations

- Language grounding uses rule-based NLP; large language model integration is not validated.
- Ethical acceptability is not established by geometric proximity alone; human-subject studies are required.
- Trust dynamics are a simple linear model; real trust formation is more complex.
- EWAP and NavWareSet evaluations are offline; live pedestrian interaction is not tested.
- Independent consented human-interaction evaluation remains an open gate.

---

## Next Research Step

The strongest extension is LLM-grounded ethical constraint generation:

```text
operator voice / text instruction
      ↓
LLM (GPT-4 / Claude) → structured ethical constraint JSON
      ↓
EthicalZones update
      ↓
realtime replanning with updated cost function
```

This would connect C10 directly to C11 VLM navigation and C03 belief-risk planning.

---

## Conclusion

Contribution 10 extends DynNav navigation from physically safe to ethically aware, adding a language-driven layer of human-context constraints that modulate the planner's cost function.

The trust dynamics model provides a principled mechanism for the robot to become more cautious when operator trust is low, linking ethical compliance to long-term human-robot interaction quality.

[Research dossier](RESEARCH_DOSSIER_EN.md) · [EWAP evidence](../../evidence/c10_ewap_pedestrian_context_2026-12-10.json) · [NavWareSet evidence](../../evidence/c10_navwareset_proximity_2026-12-10.json)

## Dataset programme — retained audit

- official source: <https://anr-navware.github.io/navwareset/>
- remaining gate: Independent consented human-interaction policy and ethical annotations needed.

## Historical audit — 2026-12-10

Validate human instructions and human-aware navigation constraints.

Guard tests do not establish real human-subject validation.

Use licensed or consented human-motion/instruction data, independent annotations and appropriate approval.

---

## Navigation

- [DynNav project root](../../README.md)
- [Parent directory guide](../README.md)
