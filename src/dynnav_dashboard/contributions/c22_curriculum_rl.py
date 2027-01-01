"""C22 — Curriculum: the kept paired trainings."""

from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st

from ..config import COLORS
from ..measured import FOLLOWUP, curriculum_runs
from ._common import apply_theme, explanation_block, interpretation_block, metrics_row, section_header


def render(st_ctx=st) -> None:
    """Show 40 pairs of trained policies; nothing is trained or invented here."""
    explanation_block(
        "C22 — Curriculum: start easy, then harder",
        "When the robot is rewarded only for arriving, a hard task gives it nothing to learn from at first. "
        "A curriculum starts with easy scenes and moves on when the robot succeeds. Here both ways get the same "
        "10,240 training steps, and both are tested on the hardest scenes.",
    )
    runs = curriculum_runs()
    if not runs:
        st.info(f"The training results are not in this installation. They are in {FOLLOWUP} of the repository.")
        return

    steps = st.radio("Show", ("Steps to the goal", "Share of scenes solved"), horizontal=True, key="c22_show") == (
        "Steps to the goal"
    )
    flat, staged = ("flat_steps", "curriculum_steps") if steps else ("flat_success", "curriculum_success")
    section_header("Each pair of points is one random seed")
    figure = go.Figure()
    for key, name, colour in ((flat, "Only the hard task", "danger"), (staged, "Curriculum", "success")):
        figure.add_trace(
            go.Scatter(
                x=[run["seed"] for run in runs],
                y=[run[key] for run in runs],
                mode="markers",
                name=name,
                marker={"color": COLORS[colour], "size": 9},
            )
        )
    figure.update_xaxes(title="Random seed")
    figure.update_yaxes(title="Steps (fewer is better)" if steps else "Share solved", rangemode="tozero")
    st.plotly_chart(apply_theme(figure, height=340), use_container_width=True)

    def mean(key: str) -> float:
        return sum(run[key] for run in runs) / len(runs)

    metrics_row(
        [
            ("Steps, hard task only", f"{mean('flat_steps'):.0f}", COLORS["danger"]),
            ("Steps, curriculum", f"{mean('curriculum_steps'):.0f}", COLORS["success"]),
            ("Solved, hard task only", f"{100 * mean('flat_success'):.0f}%", COLORS["danger"]),
            ("Solved, curriculum", f"{100 * mean('curriculum_success'):.0f}%", COLORS["success"]),
        ]
    )
    interpretation_block(
        "With equal training, the curriculum needed fewer steps for every seed. Synthetic world only; no physical "
        "robot took part."
    )
