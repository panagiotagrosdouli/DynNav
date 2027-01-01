# DynNav Interactive Robotics Lab

The Streamlit application is an interactive research-software environment for exploring synthetic navigation with fixed seeds, occupancy belief, uncertainty, risk-sensitive planning, dynamic obstacles, multi-robot coordination concepts, and the C01–C26 contribution demonstrations.

> The interactive laboratories are synthetic. The separate Real Robot Data page reports measured LILocBench trajectory/map-alignment evidence, NOT DynNav physical planner efficacy, Gazebo execution, certified autonomy, or safety guarantees.

## Install

```bash
python -m pip install -e ".[dashboard,dev]"
```

## Run locally

```bash
streamlit run app/dashboard.py
```

Headless startup:

```bash
streamlit run app/dashboard.py \
  --global.developmentMode false \
  --server.headless true \
  --server.address 0.0.0.0 \
  --server.port 8501
```

## Run with Docker

Build the dedicated dashboard image from the repository root:

```bash
docker build -t dynnav-streamlit .
```

Run the application:

```bash
docker run --rm -p 8501:8501 dynnav-streamlit
```

Open `http://localhost:8501`. The image runs as a non-root user and exposes a Streamlit health check at `/_stcore/health`.

To make generated result files visible on the host, mount the results directory:

```bash
mkdir -p results
docker run --rm -p 8501:8501 \
  -v "$(pwd)/results:/workspace/results" \
  dynnav-streamlit
```

The Docker image contains the interactive synthetic laboratory and retained real-data / publication evidence readers. It does not install or validate ROS2, Nav2, Gazebo, GPU drivers, or robot hardware interfaces.

The Real Robot Data page also indexes the C00–C27 recorded-data audit, links original workflow runs, and provides retained report downloads. It does not claim that replay success establishes physical robot execution.

## Page map

| Page | Purpose |
|---|---|
| Home | Entry points, capability summary, and research boundary |
| Robot Lab | Closed-loop playback, event inspection, and exports |
| Scenario Builder | Configure and export deterministic scenarios |
| Planner Arena | Compare Classical A* and Risk-aware A* on the same world |
| Belief & Mapping Lab | Inspect prior/posterior occupancy belief and uncertainty |
| Risk & Safety Lab | Compose risk layers and test supervisor thresholds |
| Dynamic Obstacles | Explore motion models, prediction, and route conflicts |
| Multi-Robot Lab | Explore synthetic fleet communication and conflicts |
| Contribution Explorer | See what was measured for C01–C26, then try each idea |
| Experiment Studio | Run single, multi-seed, comparison, and sweep experiments |
| Results & Reports | Upload, filter, replay, compare, and export manifests |
| Documentation | Browse curated repository Markdown safely |
| System Status | Inspect runtime, dependencies, and available capabilities |
| Publication Evidence | Browse pinned paper measurements, claim boundaries, and Gazebo integration evidence |
| Real Robot Data | Inspect the measured LILocBench map/trajectory replay, provenance, and limitations |
| History-Conditioned Lab | Recompute exact same-endpoint safe-return probabilities for executed paths that activate different hazards |
| Complete Project | Read every study with its evidence and limits |
| Doors That Shut | Try the door planner on a small map |
| Recorded Sensors | Validate and inspect offline LILocBench real LiDAR + odometry summary artifacts (C05/C06) |

## Contribution registry

Contribution metadata is defined in:

```text
src/dynnav_dashboard/contribution_registry.yaml
```

Renderers are registered in:

```text
src/dynnav_dashboard/contributions/__init__.py
```

Each contribution retains its own controls, plots, metrics, interpretation, and maturity information. The interactive part is a synthetic demonstration. The measured part comes from files in `results/` and says which.

## Determinism and session state

The simulation utilities use explicit random seeds. Pages preserve active scenarios, runs, filters, playback frames, and generated experiment records in Streamlit session state. Changing unrelated presentation controls should not silently replace the active run.

## Exports

Depending on the page, the app can export:

- scenario YAML and JSON;
- planner-comparison CSV;
- event logs;
- experiment manifests;
- result CSV and JSON;
- Markdown reports;
- ZIP run bundles.

The History-Conditioned Lab calls the canonical exact safe-return oracle on a controlled 5×5 topology; the slider changes the Bernoulli closure probability without fabricating a research trial.

The Publication Evidence page reads the checked-in paper evidence manifest and claim matrix. It does not execute or refresh experiments and does not establish ROS/Gazebo efficacy.

Browser downloads are generated from the current deterministic session. Persistent server-side storage is not guaranteed on Streamlit Community Cloud.

## Validation and tests

Run the integrity validator:

```bash
python scripts/validate_streamlit_app.py
```

Run the dashboard smoke tests:

```bash
pytest tests/test_streamlit_lab_smoke.py
```

Run the complete test suite:

```bash
pytest
```

Run formatting and lint checks:

```bash
ruff check .
black --check .
```

The smoke tests parse every Streamlit page, verify the C01–C26 registry/renderer contract, inspect the Docker entry point, and check that responsible evidence notices remain visible.

## Deployment notes

Entry point:

```text
app/dashboard.py
```

The dashboard requires Python 3.10+ and the `dashboard` optional dependency group. Streamlit Community Cloud installs the canonical package using the root `requirements.txt`; set the entry point to `app/dashboard.py`. No secret is required for the synthetic simulations. Use the host's secret manager if optional external integrations are added; never commit real credentials.

Community-hosted deployments may provide ephemeral filesystems. Use browser downloads for experiment persistence, and do not assume data written to `results/` survives a restart.

## Troubleshooting

**Module import failure**

```bash
python -m pip install -e ".[dashboard]"
```

**A page does not appear**

Verify its file exists under `app/pages/` and run:

```bash
python scripts/validate_streamlit_app.py
```

**Docker health check fails**

Inspect the container logs:

```bash
docker logs <container-name-or-id>
```

Confirm port `8501` is free and that the application was built from the current repository root.

**Slow contribution renderer**

Reduce grid sizes, episode counts, or sweep ranges. Contribution renderers are loaded only when selected, but expensive numerical controls still increase runtime.

**ROS2 or Gazebo unavailable**

The Streamlit app does not require or claim ROS2/Gazebo execution. Those capabilities must be validated separately in a suitable robotics environment.

## Streamlit as the primary website

GitHub Pages hosts static content, **not** a Python Streamlit process. Deploy the Streamlit app to Streamlit Community Cloud or a Python host, using the repository `main` branch and entrypoint `app/dashboard.py`, with `.[dashboard]` installed. Verify that `/_stcore/health` returns success and that the Real Robot Data page loads before updating any public domain.

The existing Next.js website remains a safe fallback. After the Streamlit URL is confirmed, configure `NEXT_PUBLIC_DYNNAV_STREAMLIT_URL` in the website build/deployment environment to make its main buttons lead to Streamlit. Do **not** use a made-up Streamlit domain or redirect users to an untested deployment. The original /researcher tool remains independently available.

For measured evidence see `app/data/lilocbench_real_map_validation.json` (pinned GitHub Actions results). The UI never calls LILocBench live and never presents dataset replay as DynNav planner execution.

### Recorded sensor timestamp audit

The Recorded Sensors page now includes a pinned official ROS bag-record timestamp nearest-neighbor audit (LaserScan to Odometry), with median/95th-percentile mismatch and a fixed 100 ms acceptance threshold. The audit uses *bag record time* rather than sensor header clocks and cannot validate TF transforms, sensor calibration or fused localization. The report can be reproduced with `python scripts/analyze_recorded_sensor_timing.py /path/to/dynamics_0.bag --output results/real_data/timing_summary.json`.

### Recorded sensor headers and TF graph

The Recorded Sensors page also shows the pinned official header timestamp/TF inventory. All 2,400 LaserScan and 2,328 Odometry messages had valid headers in the audited original bag. The published frame graph contains 32 distinct edges among 18,931 TF transform records. The requested undirected `scan_front_link` → `odom` path **was not observed** in the recorded TF edge graph; this is a frame-connectivity gap for spatial fusion, not proof that an external TF publisher cannot provide the missing transform. The observed bag-header medians were 0.148 ms (LiDAR) and 0.438 ms (Odometry), but these differences alone are NOT a clock synchronization certificate.

### Odometry-as-frame candidate bridge (recorded evidence)

The original `dynamics_0.bag` contains 2,328 Odometry messages with `header.frame_id=odom` and `child_frame_id=base_link`. The recorded TF graph connects `base_link` to `scan_front_link`, but the bag's recorded TF graph does not itself provide the complete `odom` chain. The separate candidate audit joins 2,400 LaserScan header timestamps against Odometry headers (2,400 within 100 ms; median 17.1285 ms) and records the prospective relation without creating or validating a TF transform. Full SE(3) composition and time-indexed transform checks remain unverified.

### Offline real LiDAR-to-odom projection

The original LILocBench Dingo `dynamics_0.bag` contains a recorded **dynamic** `base_link → scan_front_link` relation on `/tf`, not the expected direct `/tf_static` relation. The conservative offline projection now uses nearest timestamped recorded `/tf` transform and Odometry pose (both with a maximum 100 ms header gap), validates unit quaternions and rejects extrapolated samples. The successful sampled run projected 4,838 valid observed LaserScan endpoints from 119/120 selected scans into `odom` coordinates, with 1 rejected for temporal coverage. This is NOT a validated tf2 scan-time lookup, scan-motion deskew, global map registration or robot navigation efficacy. See `docs/studies/LILOCBENCH_DINGO_SENSOR_TIMING_AUDIT.md` for assumptions and provenance.

### Candidate real Odometry–GT XY alignment

The Recorded Sensors page presents a **candidate** rigid planar fit between authentic Dingo odometry and official LILocBench TUM ground truth. In the first successful run, 2,328 unique timestamp-matched pairs were split chronologically: 1,629 for SE(2) fitting and 699 as a later held-out segment. The measured RMSE was 0.14488 m on the fitting segment and 0.40726 m on the holdout. This is **not** a verified `map → odom` ROS transform: ground-truth sensor/body origin, extrinsic calibration, and common clock semantics remain unverified. Reproduce with `scripts/fit_dingo_odometry_to_ground_truth.py` using the official original bag and GT file; the resulting aggregate is pinned in `app/data/dingo_candidate_odom_gt_alignment.json`.

---

## Navigation

- [DynNav project root](../README.md)
