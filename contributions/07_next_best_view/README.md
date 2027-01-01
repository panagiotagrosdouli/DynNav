<h1 align="center">Scout · C07</h1>
<p align="center"><strong>Returnability-Aware Next-Best-View Exploration</strong></p>
<p align="center">DynNav · Panagiota Grosdouli</p>
<p align="center"><a href="README_GR.md">Ελληνικά</a> · <a href="robot/README.md">Scout</a> · <a href="RESEARCH_DOSSIER_EN.md">Research dossier</a></p>

<p align="center"><img src="robot/research_video.gif" width="720" alt="Scout recorded simulation"></p>

*Recorded simulation, not physical validation.* [Provenance](robot/research_video.json)

<!-- replicated-study:start -->
**Replicated simulation test: supported.** Return-aware view selection chooses views with a better chance of return.

Held-out probability that a way back remains (higher is better): 0.887 against 0.838 for the baseline (information gain per distance); difference 0.0491 [0.0275, 0.0739], 95% CI, 200 paired units. [Protocol, limits and all results](../../research_experiments/replicated/README.md).
<!-- replicated-study:end -->

## Authentic recorded-data and ROS 2 evidence

- **Recorded source:** [LILocBench LiDAR scans](https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/) — two-site offline novelty evaluation.
- **Evaluation:** Viewpoint scoring by scan novelty; classic vs. returnability-aware NBV score comparison.
- **Retained evidence:** [c07_two_site_recorded_novelty_2026-12-10.json](../../evidence/c07_two_site_recorded_novelty_2026-12-10.json) · [failed mission](robot/native_mission_observed.json) · [successful mission](robot/native_mission_wheel_imu.json).
- **Open scientific gate:** Closed-loop unknown-map exploration with matched information gain and return outcomes not established.
- **Boundary:** Known-map visibility is a proxy, not measured information gain.

<!-- dynnav-research-video:start -->
### Dedicated ROS 2 / Gazebo recording

![C07 original simulation excerpt](robot/research_video.gif)

[Full MP4, metadata and experiment artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/52960551589/artifacts/18327773314) · [Video provenance](robot/research_video.json)

Scope: scoped experiment; exit 0 (execution only). Original simulation footage, not a physical robot or proof of efficacy.
<!-- dynnav-research-video:end -->

## Recorded Gazebo motion · C07

| Stage | Evidence |
|---|---|
| Method | Select viewpoints maximising classic NBV score (IG / travel cost) or safe score (IG + returnability − risk − connectivity penalty). |
| Execution and result | Scout revised tracker: 2/2 waypoints, 0.0610 m terminal error. Earlier tracker: fail, 0.2806 m. TurtleBot3 live: outcome unverified. |
| Limitations | Known-map visibility does not measure actual information gain; physical exploration not established. |

**Files:** [code (07_next_best_view)](code/) · [code (07_nbv_exploration)](../07_nbv_exploration/code/) · [experiments](experiments/) · [results](results/)

## Scout — dedicated C07 research robot

| Engineering schematic | Measured simulated trajectory |
|:---:|:---:|
| ![Scout](robot/overview.svg) | ![Trajectory](robot/native_mission_wheel_imu.svg) |

**Intended mission:** Explore unknown environments selecting viewpoints that maximise information gain while preserving feasible return. Sensors: lidar, imu, camera.

[Robot architecture, operation and limits](robot/README.md)

---

## Plain-language summary

Autonomous exploration faces two competing objectives: maximise coverage of an unknown environment and preserve the ability to return home. Classic next-best-view (NBV) selects the viewpoint with the highest information gain per unit travel cost, without considering whether that viewpoint leaves the robot stranded.

Contribution 07 adds a returnability constraint to viewpoint selection: candidates are scored by a joint objective that rewards information gain, penalises path risk, and explicitly includes a returnability term. Only viewpoints with positive return cost margin are considered; among those, the one with highest safe score is selected.

The safe score is `IG / cost − risk_weight·risk − returnability_weight·(1 − R) − connectivity_weight·(1 − C)`, where R is returnability and C is connectivity. This ensures the robot trades some information gain for safety of return.

---

## Research Question

> **RQ07:** How can a robot select informative viewpoints while preserving feasible return?

This contribution studies:

- Classic NBV scoring: information gain divided by travel cost,
- Returnability-aware safe NBV scoring (risk + returnability + connectivity terms),
- Constrained NBV: hard returnability threshold before scoring,
- Information gain via entropy map from occupancy uncertainty,
- Scan novelty as a proxy for information gain on recorded maps,
- Frontier exploration vs. information-gain exploration comparison.

---

## Conceptual Pipeline

```text
occupancy grid + uncertainty map
        ↓
compute_entropy_map → H(x) per cell
        ↓
information_gain(viewpoint) = ∫ H(x) dx over visible cells
        ↓
ViewCandidate(IG, travel_cost, risk, returnability, connectivity)
        ↓
classic_nbv_score = IG / travel_cost
safe_nbv_score = IG/cost − risk·w_r − (1−R)·w_ret − (1−C)·w_c
        ↓
constrained_nbv: filter R > threshold, then score
        ↓
NBVScore → selected viewpoint
        ↓
ROS 2 / Nav2 navigation to viewpoint
```

---

## Mathematical Framework

A conceptual objective balances expected information gain and travel cost over return-feasible viewpoints:

$$q^*=\arg\max_{q\in\mathcal Q_{\mathrm{return}}}\left[\mathbb E[\Delta I(q)]-\lambda C(q)\right].$$

The safe NBV score extends this with explicit risk and connectivity terms:

$$s_{\text{safe}}(q) = \frac{\Delta I(q)}{C(q)} - w_r \cdot r(q) - w_{\text{ret}} \cdot (1 - R(q)) - w_c \cdot (1 - \text{conn}(q))$$

---

## Existing Components

**07_next_best_view/code:**

| Module | Key classes / functions |
|---|---|
| `nbv_scoring.py` | `ViewCandidate`, `NBVScore`, `NBVWeights`, `classic_nbv_score`, `safe_nbv_score`, `score_candidates`, `ConstrainedNBVResult`, `constrained_nbv` |

**07_nbv_exploration/code:**

| Module | Key classes / functions |
|---|---|
| `info_gain_planner.py` | `cell_entropy`, `compute_entropy_map`, `information_gain`, `pick_next_viewpoint` |
| `nbv_irreversibility_scoring.py` | `ig_surrogate_from_uncertainty`, `sample_candidates`, `score_with_irreversibility` |
| `frontier_explorer.py` | Frontier-based exploration baseline |
| `frontier_vs_infogain.py` | Comparative evaluation |
| `nbv_frontier_sampling.py` | Frontier sampling for NBV |
| `nbv_option_entropy.py` | Option-entropy extension |

---

## Files

```text
07_next_best_view/
├── README.md
├── code/
│   └── nbv_scoring.py
├── experiments/
└── results/

07_nbv_exploration/   ← companion module
├── code/
│   ├── info_gain_planner.py
│   ├── nbv_irreversibility_scoring.py
│   ├── frontier_explorer.py
│   └── frontier_vs_infogain.py
└── ...
```

---

## Quick Start

```bash
# Score a list of candidate viewpoints
python contributions/07_next_best_view/code/nbv_scoring.py

# Run frontier vs. information-gain comparison
python contributions/07_nbv_exploration/code/frontier_vs_infogain.py
```

---

## Experimental Evidence

| Configuration | Outcome |
|---|---|
| Two-site recorded LiDAR | Offline novelty evaluation |
| Scout, earlier tracker | Fail; 0.2806 m terminal error |
| Scout, revised tracker and IMU | 2/2 waypoints; 0.0610 m terminal error |
| Shared TurtleBot3 live experiment | Outcome unverified |

Common terminal-error threshold: 0.250 m. Known-map visibility is a proxy, not measured information gain.

[Recorded LiDAR](../../evidence/c07_two_site_recorded_novelty_2026-12-10.json) · [Failed mission](robot/native_mission_observed.json) · [Successful mission](robot/native_mission_wheel_imu.json)

---

## Metrics

| Metric | Meaning |
|---|---|
| Classic NBV score | IG / travel cost |
| Safe NBV score | IG/cost − risk − returnability penalty |
| Information gain | Entropy reduction in viewed cells |
| Scan novelty | New occupied/free cells discovered |
| Terminal position error | Distance from final pose to goal (m) |
| Return feasibility | Whether a path home exists after viewpoint visit |

---

## Scientific Contribution

Classic NBV maximises information gain per travel cost and may select viewpoints from which no return path exists. C07 makes this failure mode explicit by adding a return feasibility filter and a returnability term in the score. The `constrained_nbv` function provides a hard guarantee: no viewpoint with insufficient return margin is returned, regardless of its information gain.

---

## Integration

- **Receives:** Returnability map from C04 (`returnability_map.py`) for `constrained_nbv` filter
- **Receives:** Risk map from C03 or C05 for safe score penalty
- **Feeds into:** `ig_explorer/` ROS 2 package (this module's scoring logic runs in ROS 2 nodes)
- **Used by:** Tools in `tools/` for drift-aware NBV experiment (`drift_aware_nbv_experiment.py`)

---

## Limitations

- Closed-loop unknown-map exploration requires matched coverage, information gain, travel cost and return outcomes. Physical validation is not established.
- Known-map visibility is a proxy, not measured information gain.
- Scan novelty measures cells discovered, not uncertainty reduced.
- No verified physical Scout exploration trial.

---

## Next Research Step

The necessary validation is a closed-loop exploration trial on an unknown map: the robot selects viewpoints using the safe NBV scoring, executes them, and must successfully return at the end. Recording the actual entropy reduction (not visibility) and the return success rate would validate the core claim.

---

## Conclusion

Contribution 07 extends classic NBV exploration with returnability awareness: viewpoints are filtered by return feasibility before scoring, and the score explicitly penalises low returnability and high risk. Offline scan-novelty evaluation and successful commissioning runs are verified; closed-loop unknown-map exploration with actual information-gain measurement remains open.

[Full protocols and evidence](RESEARCH_DOSSIER_EN.md) · [LILocBench source](https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/)

## Dataset programme — retained audit

- official source: <https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/>
- remaining gate: Executed NBV on live unknown map with return not established.

## Historical audit — 2026-12-10

Choose informative observations while maintaining returnability.

Real-office map workflow exists; generated viewpoints are not executed sensor acquisitions.

Replay real partial scans and held-out observations; measure information gain, coverage and executed return.

---

## Navigation

- [DynNav project root](../../README.md)
- [Parent directory guide](../README.md)
