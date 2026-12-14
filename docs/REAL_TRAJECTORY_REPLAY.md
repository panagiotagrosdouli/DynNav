# Real trajectory replay — LILocBench

This workflow **uses recorded real robot positions** and a real ROS occupancy map. It is an observational data-integration milestone, **not** proof of DynNav planner efficacy or action-triggered hazards.

## Inputs

Obtain the occupancy map `map.yaml` plus its image and a TUM-format `gt_poses.txt` file from the [official LILocBench page](https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/). Follow the upstream CC BY-NC-SA 4.0 terms; do not upload or commit the raw dataset here.

Make sure the map and trajectory share the **same coordinate frame**. This script cannot infer a missing frame transform. Do not interpret outside-map or obstacle collisions as planner errors without checking alignment, footprint and map epoch.

## Run

```bash
python -m pip install -e ".[dev]"
python scripts/replay_real_trajectory.py \
  /path/to/map.yaml /path/to/gt_poses.txt \
  --output-dir results/real_data/lilocbench_replay
python -m pytest -q tests/test_real_trajectory_replay.py
```

Produces:

- `real_map_validation.json`: map/trajectory SHA-256 hashes, evidence classification, conservative map-membership diagnostics and transition counts
- `trajectory_replay.csv`: timestamped recorded XY/Z, quantized map cells, status and observation adjacency

**Important:** Only immediately adjacent consecutively observed cells are marked `adjacent_observed`. Sampling intervals that skip cells are marked `skipped_cells_unobserved`; no intermediate executed transition is inferred. These are geometry checks, not robot controller telemetry.

## Next validation gates

1. Acquire and retain original LILocBench map/pose files with SHA-256s; verify coordinate frame and timestamps against dataset metadata.
2. Replay ROS bags and validate observations from localization, obstacle layers and TF transformations.
3. Freeze a real map with prespecified start/goal pairs and benchmark planner routes separately from measured robot trajectories.
4. For history-conditioned claims, introduce **explicitly labeled modeled action-triggered hazards** or collect physically controlled triggers and closures with valid costmap observation.
5. Only claim physical efficacy after randomized matched hardware trials under the hardware safety protocol.

Citation: Trekel et al., IROS 2025, LILocBench; license CC BY-NC-SA 4.0.
