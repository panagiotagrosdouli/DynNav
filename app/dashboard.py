from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import streamlit as st
from dynnav_dashboard.config import DEFAULT_SCENARIO
from dynnav_dashboard.contributions import RENDERERS
from dynnav_dashboard.simulation import (
    build_environment,
    plan_astar,
    plan_risk_aware,
    simulate_rollout,
)

st.set_page_config(page_title="DynNav Research Portal", page_icon="🧭", layout="wide")

st.markdown(
    """
    <style>
    .block-container {max-width: 1480px; padding-top: 1.1rem; padding-bottom: 3rem;}
    .small-note {color: #94a3b8; font-size: .9rem;}
    .hero-shell {
        border: 1px solid rgba(56,189,248,.30);
        border-radius: 24px;
        padding: 2rem 2.2rem;
        background:
            radial-gradient(circle at 88% 18%, rgba(167,139,250,.24), transparent 32%),
            radial-gradient(circle at 12% 0%, rgba(34,211,238,.18), transparent 35%),
            linear-gradient(135deg, rgba(15,23,42,.96), rgba(17,24,39,.92));
        box-shadow: 0 18px 60px rgba(2,8,23,.32);
        margin-bottom: 1.4rem;
    }
    .hero-kicker {
        color: #67e8f9;
        font-size: .78rem;
        font-weight: 700;
        letter-spacing: .16em;
        text-transform: uppercase;
        margin-bottom: .65rem;
    }
    .hero-title {font-size: clamp(2.1rem, 5vw, 4.2rem); line-height: 1.02; font-weight: 800; margin: 0;}
    .hero-copy {color: #cbd5e1; font-size: 1.08rem; line-height: 1.65; max-width: 850px; margin-top: 1rem;}
    .hero-tag {
        display: inline-block;
        border: 1px solid rgba(148,163,184,.25);
        border-radius: 999px;
        padding: .38rem .72rem;
        margin: .35rem .35rem 0 0;
        color: #dbeafe;
        background: rgba(30,41,59,.55);
        font-size: .84rem;
    }
    .surface-card, .decision-card, .contribution-card {
        border: 1px solid rgba(148,163,184,.24);
        border-radius: 18px;
        padding: 1rem 1.1rem;
        background: linear-gradient(145deg, rgba(30,41,59,.72), rgba(15,23,42,.62));
        min-height: 132px;
    }
    .surface-card strong, .decision-card strong {color: #f8fafc;}
    .contribution-card {min-height: 142px;}
    .evidence-card {
        border-left: 4px solid #f59e0b;
        border-radius: 12px;
        padding: .9rem 1rem;
        background: rgba(120,53,15,.16);
    }
    </style>
    """,
    unsafe_allow_html=True,
)

CONTRIBUTIONS = {
    "C01": ("Learned A*", "Learning-guided search and heuristic trade-offs"),
    "C02": ("Uncertainty estimation", "EKF/UKF-style uncertainty and calibration"),
    "C03": ("Risk-aware planning", "CVaR-style route selection"),
    "C04": ("Returnability", "Recoverability and irreversibility"),
    "C05": ("Safe-mode FSM", "Runtime supervision and safe-stop logic"),
    "C06": ("Energy & connectivity", "Mission feasibility under resource limits"),
    "C07": ("Next-best view", "Safe active exploration"),
    "C08": ("Security IDS", "Navigation anomaly and intrusion detection"),
    "C09": ("Multi-robot", "Coordination, belief sharing, and allocation"),
    "C10": ("Human-aware navigation", "Social costs and personal-space reasoning"),
    "C11": ("VLM navigation agent", "Validate semantic goals before metric navigation"),
    "C12": ("Diffusion occupancy", "Future occupancy prediction"),
    "C13": ("World model", "Latent dynamics and imagined rollouts"),
    "C14": ("Causal risk", "Structural causal risk attribution"),
    "C15": ("Neuromorphic sensing", "Event-driven perception"),
    "C16": ("Federated learning", "Distributed navigation learning"),
    "C17": ("Topological maps", "Semantic-topological planning"),
    "C18": ("CBF/STL shields", "Formal runtime safety constraints"),
    "C19": ("LLM mission planner", "Language instructions to structured missions"),
    "C20": ("Failure explainer", "Multimodal failure interpretation"),
    "C21": ("PPO navigation", "Policy optimisation playground"),
    "C22": ("Curriculum RL", "Progressive task difficulty"),
    "C23": ("Gaussian splatting", "Scene representation for navigation"),
    "C24": ("NeRF uncertainty", "Implicit mapping and uncertainty"),
    "C25": ("Adversarial simulator", "Robustness under navigation attacks"),
    "C26": ("BFT swarm", "Byzantine-resilient swarm consensus"),
}

st.title("🧭 DynNav | Research & Real-Data Portal")
st.page_link("pages/15_Real_Robot_Data.py", label="🛰️ Real robot trajectories and dataset evidence C00–C27")
st.page_link("pages/17_Recorded_Sensors.py", label="📡 Recorded LiDAR, odometry and TF")
st.page_link("pages/14_Publication_Evidence.py", label="📑 Publication and retained experiments")
st.page_link("pages/19_Doors_That_Shut.py", label="🚪 Doors that shut: try the planner")
st.page_link("pages/18_History_Conditioned_Lab.py", label="C00 — History-conditioned planning lab")
st.caption("C01–C26 have dedicated interactive renderers; C00 has a separate lab and C27 is covered in the evidence catalogue.")
st.caption(
    "Explore the complete navigation loop or open any contribution and change its parameters interactively."
)
st.info(
    "The interactive playground below is synthetic. The linked evidence pages separately display recorded real data and retained experiments. These graphics explain algorithms and controlled simulations; "
    "they are not ROS 2, hardware, field-validation, or certified-safety evidence."
)

def _open_contribution() -> None:
    st.session_state["dashboard_page"] = "🧪 Contribution playground"


with st.sidebar:
    st.header("Navigate")
    page = st.radio(
        "Dashboard page",
        ["🏠 Overview", "🤖 Closed-loop robot", "🧪 Contribution playground"],
        index=0,
        key="dashboard_page",
    )
    st.divider()
    selected = st.selectbox(
        "Choose contribution",
        list(CONTRIBUTIONS),
        format_func=lambda code: f"{code} — {CONTRIBUTIONS[code][0]}",
        key="selected_contribution",
        on_change=_open_contribution,
    )
    st.caption("Each contribution has its own controls, graphics, metrics, and interpretation.")

if page == "🏠 Overview":
    st.markdown(
        """
        <div class="hero-shell">
          <div class="hero-kicker">DynNav · Interactive Robotics Research</div>
          <h1 class="hero-title">Make every navigation decision explainable.</h1>
          <p class="hero-copy">
            Explore how a robot observes an incomplete world, reasons about uncertainty and risk,
            preserves recoverability, and adapts its route when the environment changes.
          </p>
          <span class="hero-tag">26 contribution labs</span>
          <span class="hero-tag">Synthetic closed-loop simulation</span>
          <span class="hero-tag">Retained evidence catalogue</span>
          <span class="hero-tag">ROS 2 / Gazebo boundary made explicit</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("### Choose your next move")
    start_cols = st.columns(4, gap="medium")
    with start_cols[0]:
        st.markdown(
            '<div class="surface-card"><strong>▶️ Drive the robot</strong><br><br>'
            "Watch a closed-loop mission react to moving obstacles, uncertainty, and replanning.</div>",
            unsafe_allow_html=True,
        )
        st.page_link("pages/02_Robot_Lab.py", label="Open Robot Lab", icon="▶️")
    with start_cols[1]:
        st.markdown(
            '<div class="surface-card"><strong>🔬 Explore the research</strong><br><br>'
            "Run the C01–C26 contribution renderers with their own controls and interpretations.</div>",
            unsafe_allow_html=True,
        )
        st.page_link("pages/09_Contribution_Explorer.py", label="Open Explorer", icon="🔬")
    with start_cols[2]:
        st.markdown(
            '<div class="surface-card"><strong>🛰️ Inspect real data</strong><br><br>'
            "Read the retained LILocBench replay, sensor audits, provenance, and limitations.</div>",
            unsafe_allow_html=True,
        )
        st.page_link("pages/15_Real_Robot_Data.py", label="Open Evidence", icon="🛰️")
    with start_cols[3]:
        st.markdown(
            '<div class="surface-card"><strong>📑 Read the science</strong><br><br>'
            "Connect the interactive demonstrations to the publication evidence and claim boundary.</div>",
            unsafe_allow_html=True,
        )
        st.page_link("pages/14_Publication_Evidence.py", label="Open Publication Evidence", icon="📑")

    st.markdown("### Explore the full DynNav stack")
    st.caption(
        "Every major surface has a direct entry point: interactive labs, research experiments, "
        "recorded evidence, documentation, and the complete repository atlas."
    )
    stack_groups = [
        (
            "🧪 Interactive labs",
            [
                ("Robot Lab", "pages/02_Robot_Lab.py", "🤖"),
                ("Scenario Builder", "pages/03_Scenario_Builder.py", "🗺️"),
                ("Planner Arena", "pages/04_Planner_Arena.py", "🏁"),
                ("Belief & Mapping", "pages/05_Belief_Mapping_Lab.py", "🧭"),
                ("Risk & Safety", "pages/06_Risk_Safety_Lab.py", "🛡️"),
                ("Dynamic Obstacles", "pages/07_Dynamic_Obstacles.py", "↗️"),
                ("Multi-Robot Lab", "pages/08_Multi_Robot_Lab.py", "🤖"),
            ],
        ),
        (
            "🔬 Research workflow",
            [
                ("Contribution Explorer", "pages/09_Contribution_Explorer.py", "🔬"),
                ("Experiment Studio", "pages/10_Experiment_Studio.py", "🧪"),
                ("Results & Reports", "pages/11_Results_Reports.py", "📊"),
                ("Documentation", "pages/12_Documentation.py", "📚"),
                ("System Status", "pages/13_System_Status.py", "✅"),
                ("History-Conditioned Lab", "pages/18_History_Conditioned_Lab.py", "🧩"),
            ],
        ),
        (
            "📑 Evidence & project map",
            [
                ("Publication Evidence", "pages/14_Publication_Evidence.py", "📑"),
                ("Real Robot Data", "pages/15_Real_Robot_Data.py", "🛰️"),
                ("Recorded Sensors", "pages/17_Recorded_Sensors.py", "📡"),
                ("Complete Project Atlas", "pages/16_Complete_Project.py", "🗂️"),
                ("Project Home", "pages/01_Home.py", "🏠"),
            ],
        ),
    ]
    stack_cols = st.columns(3, gap="large")
    for col, (heading, links) in zip(stack_cols, stack_groups, strict=False):
        with col:
            st.markdown(f"**{heading}**")
            for label, target, icon in links:
                st.page_link(target, label=label, icon=icon)

    st.divider()
    st.markdown("### The lab at a glance")
    glance = st.columns(4)
    glance[0].metric("Interactive modules", "26", "C01–C26")
    glance[1].metric("Planning modes", "2", "Classical + risk-aware A*")
    glance[2].metric("Simulation previews", "4", "Gazebo / RViz2")
    glance[3].metric("Physical trials", "0", "evidence boundary")

    st.divider()
    st.markdown("### Robot simulation gallery")
    st.caption(
        "Recorded Gazebo/RViz2 previews from the repository. They demonstrate simulation "
        "integration and presentation quality; they are not physical-robot validation or safety certification."
    )
    gallery = [
        ("C01 · Atlas", "contributions/01_learned_astar/robot/research_video.gif",
         "Learned A* / Nav2"),
        ("C03 · Aegis", "contributions/03_belief_risk_planning/robot/research_video.gif",
         "Belief and risk planning"),
        ("C04 · Odysseus", "contributions/04_irreversibility_returnability/robot/research_video.gif",
         "Returnability and irreversibility"),
        ("C07 · Scout", "contributions/07_next_best_view/robot/research_video.gif",
         "Next-best-view exploration"),
    ]
    for row_start in range(0, len(gallery), 2):
        cols = st.columns(2, gap="medium")
        for col, (label, asset, subtitle) in zip(cols, gallery[row_start : row_start + 2], strict=False):
            with col:
                image_path = Path(__file__).resolve().parents[1] / asset
                if image_path.is_file():
                    st.image(str(image_path), use_container_width=True)
                st.markdown(f"**{label}**  \n{subtitle}")
                st.caption("Gazebo / RViz2 simulation recording")

    st.divider()
    left, right = st.columns([1.45, 1], gap="large")
    with left:
        st.markdown("### One navigation loop")
        st.code(
            "observe → update belief → estimate uncertainty/risk → plan → "
            "monitor → continue / replan / recover / stop → record evidence",
            language="text",
        )
        st.markdown(
            '<div class="surface-card"><strong>What makes DynNav different?</strong><br><br>'
            "The robot is not judged only by whether it can reach a point. "
            "The lab also exposes uncertainty, risk, returnability, resource limits, "
            "and the reasoning behind each route decision.</div>",
            unsafe_allow_html=True,
        )
    with right:
        st.markdown("### Start from the evidence")
        st.page_link("pages/17_Recorded_Sensors.py", label="Recorded LiDAR & odometry", icon="📡")
        st.page_link("pages/18_History_Conditioned_Lab.py", label="History-conditioned lab", icon="🧠")
        st.page_link("pages/13_System_Status.py", label="System status", icon="🧪")
        st.page_link("pages/16_Complete_Project.py", label="Complete project map", icon="🗂️")

    st.markdown(
        """
        <div class="evidence-card">
          <strong>Evidence boundary</strong><br>
          The interactive labs are synthetic demonstrations. The retained real-data pages report
          dataset replay and audit evidence; they do not prove DynNav physical planner efficacy,
          ROS 2 deployment readiness, formal safety guarantees, or universal planner superiority.
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.stop()

if page == "🧪 Contribution playground":
    title, description = CONTRIBUTIONS[selected]
    st.markdown(f"## {selected} — {title}")
    st.caption(description)
    renderer = RENDERERS.get(selected)
    if renderer is None:
        st.error(f"No dashboard renderer is registered for {selected}.")
    else:
        renderer(st)
    st.divider()
    st.markdown(
        '<p class="small-note">Change the sliders and controls to observe how assumptions alter '
        'paths, fields, decisions, metrics, or learned behaviour.</p>',
        unsafe_allow_html=True,
    )
    st.stop()

# Closed-loop robot page.
with st.sidebar:
    st.divider()
    st.header("Scenario controls")
    seed = st.number_input("Random seed", min_value=0, max_value=100_000, value=7, step=1)
    risk_weight = st.slider("Risk weight", 0.0, 6.0, 2.5, 0.1)
    planner_mode = st.radio("Planner", ["Risk-aware A*", "Classical A*"], index=0)
    dynamic_step_every = st.slider("Move obstacles every N steps", 1, 6, 2)
    show_uncertainty = st.checkbox("Overlay uncertainty", value=True)
    show_risk = st.checkbox("Overlay risk", value=True)
    show_baseline = st.checkbox("Show initial A* baseline", value=True)

cfg = replace(DEFAULT_SCENARIO, random_seed=int(seed), risk_weight=float(risk_weight))
env = build_environment(cfg, seed=int(seed))
baseline = plan_astar(env, cfg.start, cfg.goal)
risk_plan = plan_risk_aware(env, cfg.start, cfg.goal, cfg.risk_weight)
rollout = simulate_rollout(
    env,
    cfg,
    use_risk_aware=planner_mode == "Risk-aware A*",
    dynamic_step_every=int(dynamic_step_every),
)

if not rollout.frames:
    st.error("The simulation produced no frames for this scenario.")
    st.stop()

frame_index = st.slider("Simulation step", 0, len(rollout.frames) - 1, 0) if len(rollout.frames) > 1 else 0
frame = rollout.frames[frame_index]
robot_x, robot_y = frame.robot
local_risk = float(frame.risk_snapshot[robot_y, robot_x])
local_uncertainty = float(env.uncertainty[robot_y, robot_x])

if rollout.reached_goal and frame.step == rollout.frames[-1].step:
    supervisor_state = "GOAL REACHED"
elif not frame.path_remaining:
    supervisor_state = "SAFE STOP"
elif frame.replanned:
    supervisor_state = "REPLAN"
elif local_risk >= 0.70 or local_uncertainty >= 0.75:
    supervisor_state = "CAUTION"
else:
    supervisor_state = "NORMAL"

metrics = st.columns(6)
metrics[0].metric("Step", frame.step)
metrics[1].metric("Supervisor", supervisor_state)
metrics[2].metric("Replans", frame.replan_count)
metrics[3].metric("Local risk", f"{local_risk:.3f}")
metrics[4].metric("Uncertainty", f"{local_uncertainty:.3f}")
metrics[5].metric("Path cells", len(frame.path_remaining))

live_tab, metrics_tab, pipeline_tab = st.tabs(["Live graphics", "Metrics", "Decision pipeline"])
with live_tab:
    plot_col, decision_col = st.columns([2.2, 1])
    with plot_col:
        fig, ax = plt.subplots(figsize=(9.5, 7.2))
        occupancy = np.clip(env.static + frame.dynamic_snapshot, 0, 1)
        ax.imshow(occupancy, origin="lower", cmap="Greys", alpha=0.90)
        if show_uncertainty:
            ax.imshow(env.uncertainty, origin="lower", cmap="Purples", alpha=0.25)
        if show_risk:
            ax.imshow(frame.risk_snapshot, origin="lower", cmap="Oranges", alpha=0.28)
        if show_baseline and baseline.path:
            bx, by = zip(*baseline.path, strict=False)
            ax.plot(bx, by, "--", linewidth=1.5, label="Initial A* route")
        if frame.path_remaining:
            px, py = zip(*frame.path_remaining, strict=False)
            ax.plot(px, py, linewidth=2.8, label="Active route")
        dyn_y, dyn_x = np.where(frame.dynamic_snapshot > 0.5)
        if len(dyn_x):
            ax.scatter(dyn_x, dyn_y, marker="s", s=38, label="Moving obstacle")
        ax.scatter(robot_x, robot_y, marker="o", s=130, label="Robot")
        ax.scatter(*cfg.goal, marker="*", s=180, label="Goal")
        ax.set_title(f"Closed-loop navigation — step {frame.step}")
        ax.set_aspect("equal")
        ax.legend(loc="upper left", fontsize=8)
        st.pyplot(fig, clear_figure=True)
    with decision_col:
        explanations = {
            "REPLAN": "A moving or newly observed obstacle compromised the route, so DynNav planned again.",
            "CAUTION": "The route remains available, but local risk or uncertainty is elevated.",
            "SAFE STOP": "No usable route is currently available, so the supervisor avoids unsafe motion.",
            "GOAL REACHED": "The robot reached its goal and the episode terminated.",
            "NORMAL": "The active path remains traversable and the monitored signals remain below caution thresholds.",
        }
        st.markdown(
            f'<div class="decision-card"><strong>{supervisor_state}</strong><br><br>'
            f'{explanations[supervisor_state]}</div>',
            unsafe_allow_html=True,
        )
        st.progress(min(max(local_risk, 0.0), 1.0), text=f"Risk: {local_risk:.3f}")
        st.progress(min(max(local_uncertainty, 0.0), 1.0), text=f"Uncertainty: {local_uncertainty:.3f}")
        st.write(f"Robot cell: `{frame.robot}`")
        st.write(f"Replanned now: `{'yes' if frame.replanned else 'no'}`")

with metrics_tab:
    st.dataframe(
        {
            "metric": ["success", "path cells", "expansions", "runtime ms", "cost", "average risk", "maximum risk"],
            "A*": [baseline.success, len(baseline.path), baseline.expansions, round(baseline.runtime_ms, 3), round(baseline.cost, 3), round(baseline.avg_risk, 3), round(baseline.max_risk, 3)],
            "Risk-aware A*": [risk_plan.success, len(risk_plan.path), risk_plan.expansions, round(risk_plan.runtime_ms, 3), round(risk_plan.cost, 3), round(risk_plan.avg_risk, 3), round(risk_plan.max_risk, 3)],
        },
        use_container_width=True,
        hide_index=True,
    )
    st.json({
        "reached_goal": rollout.reached_goal,
        "distance": round(rollout.total_distance, 3),
        "total_replans": rollout.total_replans,
        "average_risk": round(rollout.avg_risk, 3),
        "maximum_risk": round(rollout.max_risk, 3),
        "average_compute_ms": round(rollout.avg_compute_ms, 3),
    })

with pipeline_tab:
    st.markdown(
        """
        1. **Observe** the map and moving obstacles.
        2. **Estimate** occupancy uncertainty and spatial risk.
        3. **Plan** using geometric cost alone or geometric cost plus risk.
        4. **Monitor** the forward route for invalidation.
        5. **Decide** whether to continue, enter caution, replan, or stop.
        6. **Record** paths, timings, risk exposure, replans, and outcome.
        """
    )

st.divider()
st.markdown(
    '<p class="small-note">Install with <code>python -m pip install -e ".[dashboard]"</code> and run '
    '<code>streamlit run app/dashboard.py</code>.</p>',
    unsafe_allow_html=True,
)
