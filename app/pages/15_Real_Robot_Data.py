"""Real recorded robot trajectory map-alignment evidence; not planner efficacy."""

from __future__ import annotations

import json

import pandas as pd
import streamlit as st

from dynnav_dashboard.real_data_evidence import load_lilocbench_evidence
from dynnav_dashboard.recorded_programme import MANIFEST, REPOSITORY, ROOT, load_recorded_programme
from dynnav_dashboard.revalidation import load_revalidation

st.set_page_config(page_title="DynNav | Real Robot Data C00–C27", page_icon="🛰️", layout="wide")
st.title("🛰️ Real Robot Data | C00–C27")
st.subheader("Recorded-data research programme")
try:
    programme = load_recorded_programme()
except (OSError, ValueError, TypeError, KeyError) as exc:
    st.error(f"Cannot load the recorded-data catalogue: {exc}")
else:
    tracks = programme["tracks"]
    st.caption(f"Retained audit date: {programme['date']}. {programme['scope']}")
    a, b, c = st.columns(3)
    a.metric("Research tracks indexed", len(tracks))
    b.metric("Scoped successful replays", sum(row["execution"] == "success" for row in tracks))
    c.metric("Tracks with full real-world validation", sum(row["full_real_world_validation"] for row in tracks))
    st.dataframe(pd.DataFrame([
        {"Track": row["id"], "Dataset": row["dataset"], "Execution": row["execution"],
         "Scope": row["scope"], "Remaining gate": row["remaining_gate"]}
        for row in tracks
    ]), hide_index=True, use_container_width=True)
    selected_id = st.selectbox("Inspect a recorded-data contribution", [row["id"] for row in tracks])
    selected = next(row for row in tracks if row["id"] == selected_id)
    st.write(selected["scope"])
    st.warning(selected["remaining_gate"])
    st.link_button("Original workflow run", f"{REPOSITORY}/actions/runs/{selected['run_id']}")
    st.link_button("Retained report on GitHub", f"{REPOSITORY}/blob/main/{selected['retained_report']}")
    report_path = ROOT / selected["retained_report"]
    st.download_button("Download retained report", report_path.read_bytes(), report_path.name)
    with st.expander("Provenance and validation boundary"):
        st.json(selected)
    st.download_button("Download C00–C27 audit manifest", MANIFEST.read_bytes(), MANIFEST.name, mime="application/json")
    st.caption("Successful scoped replay is not physical DynNav execution. Shared runs and reports are not independent datasets.")

st.divider()
st.subheader("C00–C27 authentic-data rerun receipts")
try:
    reruns = load_revalidation()
except (OSError, ValueError, TypeError, KeyError) as exc:
    st.error(f"Cannot reconcile the programme contracts: {exc}")
else:
    st.caption(f"Historical snapshot: {reruns['observed_date']} · head {reruns['head_sha'][:12]}. Not live status.")
    st.caption(reruns["scope"])
    st.metric("Distinct requested workflows with receipts", reruns["workflow_count"])
    st.dataframe(pd.DataFrame([
        {"Track": row["id"], "Evidence class": row["evidence_class"],
         "Rerun status at snapshot": row["rerun_status"],
         "Workflow conclusion": row["rerun_conclusion"] or "not completed",
         "Historical archive inspected": row["historical_archive_reviewed"],
         "Remaining gate": row["remaining_gate"]}
        for row in reruns["tracks"]
    ]), hide_index=True, use_container_width=True)
    choice = st.selectbox("Inspect a rerun receipt", [row["id"] for row in reruns["tracks"]])
    receipt = next(row for row in reruns["tracks"] if row["id"] == choice)
    st.link_button("Open actual rerun (live status on GitHub)", f"{REPOSITORY}/actions/runs/{receipt['rerun_id']}")
    st.link_button("Declared dataset source (may differ from exact replay inputs)", receipt["declared_source"])
    st.caption("A shared workflow conclusion is not a per-algorithm scientific pass. Retained-report hashes identify repository files, not raw dataset or archived run hashes.")
    st.download_button("Download reconciled evidence inventory", json.dumps(reruns, indent=2, allow_nan=False),
                       "c00_c27_revalidation_inventory.json", mime="application/json")

st.divider()
st.subheader("LILocBench measured trajectory")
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
