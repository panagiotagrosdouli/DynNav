# Contribution 17 — Topological Semantic Maps

<!-- replicated-study:start -->
**Replicated simulation test: supported.** Planning on the room graph searches fewer states.

States searched (lower is better): 25 against 453 for the baseline (breadth-first search on the grid); difference -428 [-463, -394], 95% CI, 182 paired units. [Protocol, limits and all results](../../research_experiments/replicated/README.md).
<!-- replicated-study:end -->

## Authentic recorded-data and ROS 2 evidence

- **Recorded source:** [LILocBench office; Matterport connectivity](https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/).
- **Evaluation:** Build topology from actual occupancy, validate route integrity; semantic labels separate.
- **Retained evidence:** [report](../../contributions/17_topological_semantic_maps/results/matterport_connectivity.json) · [replay workflow](../../.github/workflows/c17-semantic-integrity.yml).
- **Open scientific gate:** Calibrated RGB-D and independent semantic labels needed; stub labels not visual grounding.
- **Boundary:** Recorded-data replay and generated Gazebo observations are separate; neither is a new physical DynNav trial.

<!-- dynnav-research-video:start -->
### Dedicated ROS 2 / Gazebo recording

![C17 original simulation excerpt](robot/research_video.gif)

[Full MP4, metadata and experiment artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/52960551589/artifacts/18329260547) · [Video provenance](robot/research_video.json)

Scope: scoped experiment; exit 0 (execution only). Original simulation footage, not a physical robot or proof of efficacy.
<!-- dynnav-research-video:end -->

> **Exact geometry audit:** [EXACT_CONNECTIVITY_PROTOCOL.md](EXACT_CONNECTIVITY_PROTOCOL.md) adds exhaustive connected/disconnected free-cell pair verification, adjacency checks and JSON reload at three fixed scales. Nine local fixture tests passed; the new authentic-map replay remains pending.

## Recorded Gazebo motion · C17

![C17 Gazebo](robot/rendered.gif)

### What was implemented and measured — Cartographer

| Stage | Evidence |
|---|---|
| Method | Query a known categorical dock graph, select a topological route and execute it with wheel/IMU feedback. |
| Execution and result | 4 waypoints; terminal error 0.0701 m. |
| Limitations | No live semantic recognition or autonomous semantic map construction. |

**Files:** [implementation or weights](../../scripts/research_missions/run_missions.py) · [measured report](../../robots/nine_run_49313398996.json) · [run 49313398996](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49313398996) · [SDF](robot/model.sdf) · [docs](docs/) · [experiments](experiments/) · [results](results/) · [tests](tests/).

**Data and reproduction:** [matterport_connectivity.json](../../contributions/17_topological_semantic_maps/results/matterport_connectivity.json). [Run the fleet](../../robots/README.md#run-one-or-more-robots) · [verify the recordings](../../scripts/rendered_fleet/extract_verified.py). The GIF contains five original frames from motion commissioning, not a video of the separate algorithm-specific mission. Full validation remains open.

Independent verification of all 5 original frames, SHA-256 digests and MCAP messages: [fleet verification report](../../robots/rendered_verification_49300308130.json). Rendering evidence does not certify a complete research mission or physical robot.

Five observed camera frames. Motion commissioning recorded scan × 27, rgb × 16, depth × 16. The shared batch MCAP contains 4015 messages. This simulation checks motion and sensors only.

[Frame](robot/rendered.png) · [Trajectory](robot/rendered.csv) · [Metadata](robot/rendered.json) · [ROS bag](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49300308130/artifacts/16759187229)

## Cartographer — dedicated C17 research robot

![Cartographer robot design and intended function](robot/overview.svg)

**Intended mission:** Build a semantic topological map. Sensors: imu, lidar, rgb, depth. Dedicated Gazebo model and ROS 2 topics `/model/c17/...`.

[Robot architecture, operation and limits](robot/README.md) · [SDF](robot/model.sdf) · [ROS 2/Gazebo runs and trajectory artifacts](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/research-robot-fleet.yml).

The image is a design schematic. Initial commissioning measures simulator motion and messages, not validation of the intended mission or a physical robot.

### Measured ROS 2 / Gazebo execution — 2026-12-14

![Measured Cartographer trajectory and speed](robot/measured_commissioning.svg)

**PASS — motion commissioning:** displacement 0.641 m, 101 world pose samples, 101 wheel odometry messages and 108 IMU messages. This is executed simulation, not physical robot data. The motion check does not establish contribution mission efficacy.

[Measured JSON](robot/measured_commissioning.json) · [Raw run artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965/artifacts/16752659194)

[Ελληνικά](README_GR.md)

## Authentic data — 2026-12-10 update

**Research objective:** Construct semantic navigation graphs from observations.

**Evidence status:** Semantic software integrity is not calibrated real mapping.

**Next scientific gate:** Acquire RGB/depth, calibrated poses and independent semantic labels; evaluate graph edges and geometry.

Offline observations do not establish physical robot execution. Synthetic studies remain historical/software controls, not authentic-data acceptance evidence. [Repository-wide plan](../../docs/AUTHENTIC_DATA_TRANSITION.md).

[![Module](https://img.shields.io/badge/Module-17-purple)](.) [![Type](https://img.shields.io/badge/Type-Mapping%20%2F%20Grounding-blue)](.) [![Status](https://img.shields.io/badge/Status-Core%20Upgraded-brightgreen)](.)

> **Executable semantic graph integrity upgrade:** [GRAPH_INTEGRITY_REPORT.md](GRAPH_INTEGRITY_REPORT.md) documents deterministic cross-process stub embeddings, preserved semantic embeddings and exact graph topology during JSON persistence, fail-closed malformed inputs, actual tests and honest scientific limitations. The model remains an untrained random label stub, **not CLIP or a physically validated robot map**.

## Plain-language summary

A robot does not always need to plan over every grid cell.

For long-horizon navigation, it can reason over meaningful places:

```text
kitchen → corridor → robotics lab → exit
```

Contribution 17 builds a sparse graph of semantic zones. Nodes represent named places such as rooms, corridors, exits, and labs. Edges represent traversable transitions such as doors, open passages, or narrow connections.

The upgraded version adds a benchmark for semantic grounding and route repair after a transition becomes blocked.

---

## Research Question

> **RQ17:** Does a topological-semantic representation reduce long-horizon planning complexity while supporting language-grounded navigation and dynamic route repair?

This contribution studies:

- semantic place graphs,
- sparse topological planning,
- open-vocabulary grounding,
- Dijkstra planning over semantic nodes,
- dynamic edge invalidation,
- route repair after blocked transitions.

---

## Conceptual Pipeline

```text
observations
      ↓
semantic zone detection
      ↓
node / edge graph update
      ↓
query grounding
      ↓
semantic graph planning
      ↓
metric waypoint execution
```

---

## Existing Components

The original C17 implementation includes:

- `SemanticNode`,
- `SemanticEdge`,
- `TopologicalSemanticMap`,
- node creation,
- edge creation,
- edge invalidation,
- embedding-based grounding,
- Dijkstra planning,
- serialization.

---

## New Upgrade Added

C17 now includes:

```text
topo_semantic_evaluator.py
```

This evaluator measures:

- semantic grounding top-1 accuracy,
- semantic grounding top-k accuracy,
- best semantic similarity,
- path success,
- path cost,
- number of semantic nodes in the route,
- blocked-edge handling.

---

## Files

```text
17_topological_semantic_maps/
├── README.md
├── topo_semantic_map.py
├── topo_semantic_evaluator.py
├── docs/
│   └── SCIENTIFIC_UPGRADE.md
├── experiments/
│   └── eval_topo_semantic_navigation.py
└── results/
    └── c17_topo_semantic_navigation.csv
```

---

## Quick Start

Run the topological-semantic benchmark:

```bash
python contributions/17_topological_semantic_maps/experiments/eval_topo_semantic_navigation.py
```

This generates:

```text
contributions/17_topological_semantic_maps/results/c17_topo_semantic_navigation.csv
```

---

## Benchmark

The benchmark builds a small semantic graph containing:

- kitchen,
- corridor,
- robotics lab,
- office,
- exit,
- storage room.

It evaluates:

1. whether semantic queries retrieve the correct node;
2. whether a path from kitchen to exit exists;
3. whether the graph can still route after the corridor-to-lab transition is blocked.

---

## Metrics

| Metric | Meaning |
|---|---|
| Top-1 grounding accuracy | Whether the highest-ranked semantic node is correct |
| Top-k grounding accuracy | Whether the correct node appears among the top results |
| Best similarity | Similarity of the best semantic match |
| Path found | Whether graph planning finds a valid route |
| Path cost | Total semantic traversal cost |
| Path length nodes | Number of semantic regions in the route |
| Blocked edges | Number of invalidated transitions |

---

## Scientific Contribution

The upgraded C17 contribution is not simply:

> Store semantic labels in a graph.

It is stronger:

> Evaluate whether semantic labels can be grounded to graph nodes and whether sparse topological planning can adapt when transitions become blocked.

This makes C17 a more testable semantic-navigation layer.

---

## Integration

- **Receives:** semantic goals from C11 VLM navigation
- **Receives:** natural-language missions from C19 LLM mission planner
- **Uses:** C10 ethical zones as semantic node or edge properties
- **Can explain:** route choices through C20 failure / decision explainer
- **Can guide:** C07 next-best-view exploration toward semantic frontiers

Recommended runtime interface:

```text
semantic_map_input = {
    observed_region_label,
    centroid_xy,
    semantic_embedding,
    edge_transition_type,
    blocked_transition_updates
}
```

---

## Limitations

- The current embedding function is a deterministic stub, not real CLIP.
- The benchmark is intentionally small and synthetic.
- Semantic label uncertainty is not yet modeled.
- Real deployment requires semantic segmentation, visual place recognition, loop closure, and metric-topological alignment.
- Dynamic graph repair is limited to edge invalidation and replanning.

---

## Next Research Step

The strongest extension is uncertainty-aware semantic grounding:

```text
VLM / CLIP evidence
      ↓
semantic node belief
      ↓
topological planner with uncertain labels
```

This would connect C17 to C02 calibration, C11 VLM validation, and C19 language planning.

---

## Conclusion

Contribution 17 establishes the topological-semantic mapping layer of DynNav.

The upgraded version adds measurable semantic grounding and blocked-transition planning evaluation, making the contribution more reproducible and research-ready.

[C17 experimental scope and outstanding checks](../../docs/RESEARCH_PROGRESS_MATRIX.md#c17)

[Mission results and experimental scope](../../docs/PHASE2_RESULTS.md)

## Independent semantic RGB-D candidate

[Original NYU Depth V2](https://cs.nyu.edu/~fergus/datasets/nyu_depth_v2.html) supplies real Kinect imagery, raw depth and dense human labels. [New acquisition/evaluation](../../.github/workflows/independent-semantic-failure.yml) freezes the official scene-disjoint split and six-class RGB/depth baseline. Pending execution; metric graph grounding remains open.

### Verified original independent data result

NYU Depth V2: original 795 training and 654 test images, 249/215 disjoint scenes. Six-class RGB/depth/position accuracy 73.21%, mIoU 30.90% vs 54.27%/9.04% majority. Door IoU is only 0.0854%; do not use as validated door detector or metric topology. [Original artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49666375719/artifacts/16940761858).

[Retained result hashes and metrics](../../evidence/independent_real_data_verified_2026-12-16.json). Physical DynNav trials: zero.

---

## Navigation

- [DynNav project root](../../README.md)
- [Parent directory guide](../README.md)
