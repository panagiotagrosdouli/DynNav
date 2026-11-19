"""Real recorded robot trajectory map-alignment evidence; not planner efficacy."""

from __future__ import annotations

import json

import pandas as pd
import streamlit as st

from dynnav_dashboard.real_data_evidence import load_lilocbench_evidence

st.set_page_config(page_title="DynNav | Real Robot Data", page_icon="🛰️", layout="wide")
st.title("🛰️ Real Robot Data | LILocBench")
st.caption("Observed Clearpath Dingo ground-truth positions on the official ROS occupancy map.")
st.warning(
    "Measured trajectory and occupancy-map checks only. The recorded route was NOT executed by "
    "DynNav; no physical DynNav planner advantage, hazard activation or certified safety is established."
)

try:
    evidence = load_lilocbench_evidence()
except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
    st.error(f"Unable to validate retained dataset evidence: {exc}")
    st.stop()

a, b, c, d = st.columns(4)
a.metric("Recorded poses", f'{evidence["pose_count"]:,}')
b.metric("Observed XY path", f'{evidence["observed_xy_path_m"]:.2f} m')
c.metric("Outside-map samples", evidence["outside_map_samples"])
d.metric("Blocked/unknown samples", evidence["blocked_or_unknown_samples"])

st.subheader("Observed consecutive-pose transitions")
chart = pd.DataFrame(
    [
        {"Observation type": "Same grid cell", "Intervals": evidence["same_cell_samples"]},
        {"Observation type": "Adjacent cells", "Intervals": evidence["adjacent_cell_transitions"]},
        {"Observation type": "Skipped cells (not interpolated)", "Intervals": evidence["skipped_cell_intervals"]},
    ]
).set_index("Observation type")
st.bar_chart(chart)
st.info(
    f'{evidence["skipped_cell_intervals"]} sampling intervals skip map cells. '
    "They are not evidence of executed intermediate trigger crossings."
)

st.subheader("What is verified?")
st.success(
    "The official map and ground-truth pose files were downloaded, parsed, and replayed in "
    "GitHub Actions. Recorded points were within the map and outside blocked/unknown cells."
)
st.write(
    "A map-membership check is not a quantitative TF/frame-alignment validation. "
    "The real-data replay is a prerequisite for benchmarking, not a planner-comparison trial."
)

with st.expander("Dataset provenance and scope"):
    st.json(evidence)
    st.markdown(
        f'[Original CI run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/'
        f'{evidence["workflow_run_id"]}) · '
        f'[Official dataset]({evidence["source_url"]}) · '
        '[Validation protocol](https://github.com/panagiotagrosdouli/DynNav/blob/main/docs/REAL_DATA_VALIDATION.md)'
    )
    st.caption(evidence["license"])

st.download_button(
    "Download aggregate evidence JSON",
    json.dumps(evidence, indent=2) + "\n",
    "lilocbench_real_map_validation.json",
    mime="application/json",
)

st.subheader("Next research milestone")
st.write(
    "Replay synchronized LiDAR, odometry, and TF; validate map-frame registration; freeze "
    "start/goal scenarios; then evaluate planner routes with observed versus assumed hazards "
    "clearly separated."
)
