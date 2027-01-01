"""C21 — PPO: the kept training runs and their evaluation."""

from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st

from ..config import COLORS
from ..measured import TRAINING, ppo_training
from ._common import apply_theme, explanation_block, interpretation_block, section_header

NAMES = {
    "greedy": "Drives straight to the goal",
    "greedy_shielded": "Straight to the goal, with shield",
    "ppo_untrained": "PPO before training",
}


def _name(key: str) -> str:
    if key in NAMES:
        return NAMES[key]
    seed = key.removeprefix("ppo_seed").split("_")[0]
    return f"PPO run {int(seed) + 1}" + (", with shield" if key.endswith("shielded") else "")


def render(st_ctx=st) -> None:
    """Show the three kept training runs; nothing is trained or invented here."""
    explanation_block(
        "C21 — Proximal Policy Optimisation (PPO)",
        "PPO improves a driving policy in small, limited steps. These are the three training runs kept in the "
        "repository, in a simple simulated world with a point-shaped robot.",
    )
    curve, policies = ppo_training()
    if not curve:
        st.info(f"The training files are not in this installation. They are in {TRAINING} of the repository.")
        return

    window = st.slider("Smoothing (updates)", 1, 25, 5, key="c21_window")
    section_header("Mean reward of an episode during training")
    figure = go.Figure()
    for seed, colour in zip((0, 1, 2), ("primary", "secondary", "accent"), strict=True):
        rows = [row for row in curve if row["seed"] == seed]
        reward = [row["mean_ep_reward"] for row in rows]
        smooth = [sum(reward[max(0, k - window + 1) : k + 1]) / min(k + 1, window) for k in range(len(reward))]
        figure.add_trace(
            go.Scatter(
                x=[row["env_steps"] for row in rows], y=smooth, name=f"Run {seed + 1}", line={"color": COLORS[colour]}
            )
        )
    figure.update_xaxes(title="Steps in the simulated world")
    figure.update_yaxes(title="Reward")
    st.plotly_chart(apply_theme(figure, height=340), use_container_width=True)

    section_header("Evaluation on 500 new scenes")
    show = st.multiselect("Policies", list(policies), default=list(policies), format_func=_name, key="c21_policies")
    st.dataframe(
        [
            {
                "Policy": _name(key),
                "Reached the goal": f"{100 * policies[key]['success_rate']:.1f}%",
                "Collision": f"{100 * policies[key]['collision_rate']:.1f}%",
                "Ran out of time": f"{100 * policies[key]['timeout_rate']:.1f}%",
                "Mean steps": f"{policies[key]['mean_steps']:.0f}",
            }
            for key in show
        ],
        hide_index=True,
        use_container_width=True,
    )
    interpretation_block(
        "The trained policies reach the goal more often than driving straight to it. The shield stops the robot before "
        "most collisions. Synthetic world only; no physical robot took part."
    )
