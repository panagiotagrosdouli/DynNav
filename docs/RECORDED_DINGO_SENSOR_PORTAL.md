# Real recorded LiDAR + Odometry in Streamlit

## Purpose and evidence source

This track reuses the existing independently implemented **C05 Safe Mode** LiDAR reader and **C06 Energy & Connectivity** odometry reader. It downloads the same official Clearpath Dingo `dynamics_0.bag` from LILocBench (Trekel et al., IROS 2025). Each reader consumes actual recorded ROS 1 messages **offline** and reports observations and explicitly modeled quantities separately.

The code in `.github/workflows/recorded-dingo-sensor-evidence.yml` verifies the original bag byte size and SHA-256 digest before replay. The combined summary rejects mismatched bag provenance or claims that physical DynNav trials occurred.

### Reproduce

Run GitHub Actions workflow **Recorded Dingo LiDAR and Odometry evidence**, then download the `dingo-real-lidar-odometry-aggregate` artifact (only a combined summary). In Streamlit, open **Recorded Sensors** and upload its `combined_summary.json`.

To run locally with a licensed original bag and installed `rosbags`:

```bash
python contributions/05_safe_mode_navigation/experiments/eval_recorded_dingo_lidar_safe_mode.py \
  /path/to/dynamics_0.bag --max-scans 500 --stride 10 \
  --output-dir results/real_data/recorded_sensors/c05
python contributions/06_energy_connectivity/experiments/eval_real_dingo_odometry_resources.py \
  /path/to/dynamics_0.bag \
  --output results/real_data/recorded_sensors/c06/summary.json
python scripts/combine_recorded_dingo_sensors.py \
  --lidar results/real_data/recorded_sensors/c05/summary.json \
  --odometry results/real_data/recorded_sensors/c06/summary.json \
  --output results/real_data/recorded_sensors/combined_summary.json
```

The aggregate report records measured scan counts, odometry steps and odometry distance as **offline replay evidence**. The LiDAR-derived proximity score is an uncalibrated heuristic; the C05 policy output is a counterfactual offline decision. The modeled Joules use an assumed J/m value; no battery power or radio-link measurements were collected.

**Do not claim** that a robot was physically controlled by DynNav, that a sampled range is a calibrated collision probability, or that this proves comparative safety. LiDAR and odometry topics are decoded from the same bag, but this alone does not validate TF synchronization or support safety claims.

## Next validation gates

1. Inspect precise topic timestamps, transforms and sensor calibration before fusing streams.
2. Derive observed dynamic-obstacle tracks from synchronized data with uncertainty and explicit failure cases.
3. Freeze start/goal map trials and baseline comparisons before analyzing performance.
4. Run separate controlled hardware trials, with safety stop and pre-registered outcome definitions, only when real hardware is available.

Dataset terms: LILocBench CC BY-NC-SA 4.0. The workflow does not upload raw bags or full scan streams.
