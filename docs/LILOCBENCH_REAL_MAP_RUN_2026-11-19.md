# LILocBench official-map replay: first real-data run

## Provenance

- **Run date:** 2026-11-19 (UTC)
- **GitHub Actions:** [Run 44490254283](https://github.com/panagiotagrosdouli/DynNav/actions/runs/44490254283)
- **Code SHA:** `78a419458d15e46c2e346b2012d28ba825d39600` (workflow run)
- **Sequence:** LILocBench `dynamics_0` ground truth from the official dataset
- **Occupancy map:** official `map_office.zip`, ROS map-server YAML + image
- **Map image SHA-256:** `8a9ff6aa0d954e7743ed7dd1801d9df2a44a4d023cfda8de6ef12daa39cd57bf`
- **Map YAML SHA-256:** `6e61ed85520c2e4638684734c738daf63c17de830a535cd8458cee14cd1fb11e`
- **Ground-truth file SHA-256:** `606f9392c1a992c9acdb5e680a9108ef7647ba8943d747435c90dfa56feaa38f`
- **Published license:** CC BY-NC-SA 4.0; Trekel et al., IROS 2025.

## Observed results (not simulated)

| Quantity | Value |
|---|---:|
| Recorded ground-truth poses | 3,194 |
| Duration | 159.951338768 s |
| Recorded XY path length | 53.966714850 m |
| Occupancy map resolution | 0.05 m |
| Poses outside map bounds | 0 |
| Poses on blocked or unknown cells | 0 |
| Consecutive observations in same map cell | 1,994 |
| Consecutive observations in adjacent map cells | 1,122 |
| Intervals with skipped map cells | 77 |

All 3,193 intervals are accounted for. The runner did **not** interpolate skipped cells into executed transitions.

## Validation

- The workflow downloaded and unpacked the official LILocBench map.
- Ground-truth pose file parsed successfully.
- The map membership check passed under conservative blocked-unknown handling.
- Three replay regression tests passed in GitHub Actions.
- The workflow uploaded the aggregate `real_map_validation.json` artifact; raw trajectory data are not redistributed.

## What the experiment does not prove

This result is observational map/trajectory ingestion. It does **not** demonstrate that DynNav planned or executed the observed trajectory, caused any environmental closure, estimated safe-return probabilities from calibrated sensor data, or improved a physical robot's navigation reliability. Map membership is **not** a quantitative frame-alignment or localization-accuracy guarantee. Any action-triggered risk model and planner comparison must be evaluated in a separate predeclared experiment.

## Next scientific gate

Replay the recorded LiDAR and odometry streams with validated TF/time synchronization; establish footprint/inflation handling; freeze the start/goal sampling protocol; compare planners on exactly the same real occupancy map; report simulated hazards separately from observed scene changes.
