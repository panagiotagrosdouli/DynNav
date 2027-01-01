# Experiments

Experiment scripts, evaluation harnesses, and protocols for validating DynNav against real and recorded datasets.

## Contents

### LILocBench (real-world lidar/odometry dataset)

| File | Purpose |
|------|---------|
| `lilocbench_common_core.py` | Shared data-loading and synchronisation utilities for LILocBench evaluation |
| `lilocbench_source_gate.py` | Gate checks that verify the LILocBench source archive is authentic |
| `eval_lilocbench_native_integration.py` | Native Python evaluation of DynNav planners on LILocBench trajectories |
| `recorded_observation_bounds.py` | Verifies recorded observation sequences stay within declared bounds |

### ROS 2 integration probes

| File | Purpose |
|------|---------|
| `ros2_c01_nav2_action_probe.py` | Probe the C01 Nav2 action server end-to-end |
| `ros2_correlated_nav2_action_probe.py` | Correlated multi-episode Nav2 action probe |

### JS/MJS evaluation harnesses

| File | Purpose |
|------|---------|
| `eval_c01_c04_offline.mjs` | Offline evaluation for C01–C04 planners (Node.js) |
| `eval_c01_c04_transfer.mjs` | Transfer evaluation for C01–C04 planners |
| `eval_mrclam_geometry_diagnostics.mjs` | Geometry diagnostics against MRCLAM dataset |
| `verify_prior_lilocbench_archives.mjs` | Verifies integrity of prior LILocBench archive downloads |

### Sub-directories

| Dir | Contents |
|-----|---------|
| `authentic_data/` | Authentic (non-synthetic) evaluation recordings |
| `c00_recorded_history/` | Recorded history snapshots for C00 baseline |
| `protocols/` | Experiment protocol YAML/JSON definitions |
| `recorded_pilots/` | Small-scale pilot recordings |
| `config/` | Experiment configuration files |

## Usage

```bash
# Run LILocBench native evaluation
python experiments/eval_lilocbench_native_integration.py

# Check observation bounds
python experiments/recorded_observation_bounds.py
```

---

## Navigation

- [DynNav project root](../README.md)
