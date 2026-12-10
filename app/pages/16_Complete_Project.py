"""Explore all research areas of DynNav without claiming unsupported runtimes."""

from __future__ import annotations

import streamlit as st

from dynnav_dashboard.project_atlas import github_url, inventory

st.set_page_config(page_title="DynNav | Entire Project", page_icon="🗂️", layout="wide")
st.title("🗂️ DynNav | Complete Project Atlas")
st.caption("One entry point to the algorithms, experiments, results, ROS 2 code, paper, and web tooling.")
st.info(
    "This is a searchable read-only source and evidence index. Listing a module does not mean it "
    "runs in the Streamlit host, has passed validation, or is hardware-ready."
)

sections = inventory()
files = sorted({name for entries in sections.values() for name in entries})
c1, c2, c3 = st.columns(3)
c1.metric("Research sections", len(sections))
c2.metric("Indexed source/document files", len(files))
c3.metric("Interactive contribution modules", "C01–C26")

st.subheader("Jump to a working lab")
for name, target in (
    ("🤖 Robot Lab", "pages/02_Robot_Lab.py"),
    ("🧪 Planner Arena", "pages/04_Planner_Arena.py"),
    ("🗺️ Mapping Lab", "pages/05_Belief_Mapping_Lab.py"),
    ("🔬 Contribution Explorer", "pages/09_Contribution_Explorer.py"),
    ("📈 Experiment Studio", "pages/10_Experiment_Studio.py"),
    ("📊 Results & Reports", "pages/11_Results_Reports.py"),
    ("📑 Publication Evidence", "pages/14_Publication_Evidence.py"),
    ("🛰️ Real Robot Data", "pages/15_Real_Robot_Data.py"),
    ("📡 Real Recorded LiDAR & Odometry", "pages/17_Recorded_Sensors.py"),
):
    st.page_link(target, label=name)

st.divider()
section = st.selectbox("Research area", list(sections))
query = st.text_input("Search filenames / subdirectories", placeholder="recoverability, ros2, lidar, C05 ...")
subset = [
    item for item in sections[section]
    if not query.strip() or query.casefold() in item.casefold()
]
st.caption(f"{len(subset):,} matching files in {section}; indexed paths link to source on GitHub.")
if not subset:
    st.warning("No matching files. Choose another research area or search term.")
else:
    for path in subset[:200]:
        st.markdown(f"- [`{path}`]({github_url(path)})")
    if len(subset) > 200:
        st.caption("Showing the first 200 matches. Narrow the search to view other entries.")

st.warning(
    "ROS 2 controllers, GitHub Actions and deployment services cannot execute inside "
    "Streamlit Community Cloud simply because their source appears in this index. "
    "Those systems run separately; the portal exposes their code and recorded evidence."
)
