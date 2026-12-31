"""Try the door-aware planner: change the doors and see which way the robot takes."""

from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st
from dynnav.commitment_hazard import CommitmentClosure, CommitmentHazardModel
from dynnav.hazard_interaction import ReturnProblem, history_plan, memoryless_plan, modular_plan
from dynnav.planners.grid_map import GridMap

WIDTH, HEIGHT = 21, 11
START, GOAL = (3, 8), (17, 8)
DOORS = {"North": (7, 8), "South": (7, 2), "Aisle": (14, 8), "Bay": (14, 2)}
WALLS = frozenset(
    (x, y)
    for x in range(WIDTH)
    for y in range(HEIGHT)
    if (x in (0, 7, 14, WIDTH - 1) or y in (0, HEIGHT - 1)) and (x, y) not in DOORS.values()
)

st.set_page_config(page_title="Doors that shut", page_icon="🚪", layout="wide")
st.title("Doors that shut behind the robot")
st.write(
    "The robot starts on the left and must reach the goal on the right, and then come home. "
    "Going through a door may later shut a door. Choose what each door does, and compare three planners."
)

grid = GridMap(WIDTH, HEIGHT, WALLS)
defaults = {"North": ("South", 0.9), "South": ("Nothing", 0.5), "Aisle": ("North", 0.9), "Bay": ("Nothing", 0.5)}
closures = []
for column, (name, cell) in zip(st.columns(4), DOORS.items(), strict=True):
    with column:
        options = ["Nothing", *DOORS]
        target = st.selectbox(f"{name} door shuts", options, index=options.index(defaults[name][0]), key=f"t_{name}")
        chance = st.slider("Chance", 0.05, 0.95, defaults[name][1], 0.05, key=f"p_{name}", disabled=target == "Nothing")
        if target != "Nothing":
            closures += [(name, cell, near, target, chance) for near in grid.neighbors4(cell)]
weight = st.slider(
    "How much detour is a safer way home worth? (steps for each factor e of reliability)", 0.0, 40.0, 12.0, 1.0
)

# One closure event per door that can shut: several triggers of one door share it.
chances: dict[str, float] = {}
for _, _, _, target, chance in closures:
    chances[target] = max(chance, chances.get(target, 0.0))
if len({name for name, *_ in closures}) > len(chances):
    st.info("Two doors shut the same door. This page then treats them as one event with the higher chance.")
model = CommitmentHazardModel(
    tuple(CommitmentClosure((cell, near), DOORS[target], chances[target]) for _, cell, near, target, _ in closures)
)
problem = ReturnProblem(grid, frozenset({START}), GOAL, model)
plans = {
    "Shortest path": modular_plan(problem, START, weight, charge=0.0),
    "Memoryless": memoryless_plan(problem, START, weight),
    "With history": history_plan(problem, START, weight),
}

for column, (title, plan) in zip(st.columns(3), plans.items(), strict=True):
    with column:
        used = [name for name, cell in DOORS.items() if cell in plan.path]
        st.subheader(title)
        st.metric("Chance to get home", f"{100 * plan.return_probability:.0f}%")
        st.write(f"{plan.length} steps, through {' and '.join(used)}.")
        figure = go.Figure()
        figure.add_scatter(
            x=[x for x, _ in WALLS], y=[y for _, y in WALLS], mode="markers", name="Wall",
            marker={"symbol": "square", "size": 13, "color": "#64748b"}, hoverinfo="skip",
        )  # fmt: skip
        figure.add_scatter(
            x=[x for x, _ in DOORS.values()], y=[y for _, y in DOORS.values()], mode="markers+text", name="Door",
            text=list(DOORS), textposition="middle right",
            marker={"symbol": "square", "size": 13, "color": "#f59e0b"},
        )  # fmt: skip
        figure.add_scatter(
            x=[x for x, _ in plan.path], y=[y for _, y in plan.path], mode="lines", name="Route",
            line={"width": 4, "color": "#2563eb"},
        )  # fmt: skip
        figure.add_scatter(
            x=[START[0], GOAL[0]], y=[START[1], GOAL[1]], mode="markers+text", name="Start and goal",
            text=["Home", "Goal"], textposition="top center", marker={"size": 13, "color": "#16a34a"},
        )  # fmt: skip
        figure.update_layout(height=300, margin={"l": 0, "r": 0, "t": 0, "b": 0}, showlegend=False)
        figure.update_xaxes(visible=False)
        figure.update_yaxes(visible=False, scaleanchor="x")
        st.plotly_chart(figure, width="stretch", key=f"map_{title}")

saved = plans["Memoryless"].objective - plans["With history"].objective
if plans["Memoryless"].certificate_gap < 1e-9:
    st.success("The memoryless plan is proved optimal here: remembering which doors were used cannot improve it.")
elif saved < 1e-9:
    st.success("These doors interact, but the memoryless plan is just as good here.")
else:
    st.warning(f"These doors interact: remembering them saves {saved:.1f} steps of cost.")
st.caption(
    "Computed live from a model with independent doors. It is not a robot run or a safety guarantee. "
    "The same planner runs in Nav2: see docs/DOORS.md."
)
