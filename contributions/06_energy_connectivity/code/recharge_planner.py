"""
recharge_planner.py

Energy-aware planner with recharge stations.

The robot has a limited battery (e0 joules). Each move consumes energy.
The planner finds the energy-feasible path to the goal, stopping at
recharge stations if necessary.

Comparison
----------
- shortest_path   : standard A* ignoring energy
- energy_optimal  : A* with energy consumption in cost
- recharge_aware  : A* that detours to stations when battery is low

State = (grid_cell, battery_level_discrete)
"""

from __future__ import annotations

import heapq
import math
from dataclasses import dataclass
from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR
from typing import Optional

import numpy as np


NEIGHBORS_4 = [(1, 0), (-1, 0), (0, 1), (0, -1)]


# ---------------------------------------------------------------------------
# Energy model
# ---------------------------------------------------------------------------

@dataclass
class BatteryConfig:
    capacity: float = 100.0      # full battery
    move_cost: float = 1.0       # energy per free step
    risk_coeff: float = 2.0      # extra energy in risky / obstacle-adjacent cells
    charge_rate: float = 100.0   # energy added per station arrival, capped at capacity


# ---------------------------------------------------------------------------
# Planner
# ---------------------------------------------------------------------------

def energy_astar(
    grid: np.ndarray,
    start: tuple[int, int],
    goal: tuple[int, int],
    stations: list[tuple[int, int]],
    battery: BatteryConfig,
    mode: str = "recharge_aware",
    risk_grid: Optional[np.ndarray] = None,
) -> dict:
    """
    Energy-aware A* with optional recharge stations.

    Parameters
    ----------
    grid      : (H, W) 0=free 1=obstacle
    start     : (x, y)
    goal      : (x, y)
    stations  : list of recharge station positions (x, y)
    battery   : BatteryConfig
    mode      : "shortest"        → ignore energy (classic A*)
                "energy_optimal"  → minimize steps + modeled energy; no recharge
                "recharge_aware"  → allow recharge stops
    risk_grid : optional (H, W) float array, risk ∈ [0,1] per cell

    Returns
    -------
    dict: found, path, path_length, energy_used, recharge_stops, expansions.
    Energy used is cumulative modeled consumption, not net battery depletion.
    Battery state is conservative at 0.1 energy units: capacity and recharge
    round down, consumption rounds up. Stations charge only after feasible
    arrival, once per arrival; charging duration and dynamics are not modeled.
    """
    grid = np.asarray(grid)
    if grid.ndim != 2 or not np.isin(grid, [0, 1]).all():
        raise ValueError("grid must be a binary 2-D array")
    if mode not in {"shortest", "energy_optimal", "recharge_aware"}:
        raise ValueError("unknown energy planning mode")
    for value in (battery.capacity, battery.move_cost, battery.risk_coeff, battery.charge_rate):
        if not math.isfinite(value) or value < 0:
            raise ValueError("battery parameters must be finite and nonnegative")
    if risk_grid is not None:
        risk_grid = np.asarray(risk_grid, dtype=float)
        if (risk_grid.shape != grid.shape or not np.isfinite(risk_grid).all()
                or (risk_grid < 0).any() or (risk_grid > 1).any()):
            raise ValueError("risk grid must match grid and be finite in [0, 1]")
    H, W = grid.shape
    stations = tuple(stations)

    def in_bounds(x, y):
        return 0 <= x < W and 0 <= y < H

    def free(x, y):
        return int(grid[y, x]) == 0

    for cell in (start, goal, *stations):
        if (len(cell) != 2 or any(not isinstance(v, (int, np.integer)) or isinstance(v, bool) for v in cell)
                or not in_bounds(*cell) or not free(*cell)):
            raise ValueError("start, goal and stations must be free integer grid cells")

    station_set = set(stations)

    def step_energy(x, y) -> float:
        if mode == "shortest":
            return 0.0
        base = battery.move_cost
        if risk_grid is not None:
            base += battery.risk_coeff * float(risk_grid[y, x])
        return base

    def h(pos: tuple[int, int]) -> float:
        return math.sqrt((pos[0]-goal[0])**2 + (pos[1]-goal[1])**2)

    # State: (x, y, battery_level)   battery_level quantised to int (×10)
    SCALE = 10
    def units(value, rounding):
        return int((Decimal(str(value)) * SCALE).to_integral_value(rounding=rounding))

    init_bat = units(battery.capacity, ROUND_FLOOR)
    max_bat = init_bat
    charge_units = units(battery.charge_rate, ROUND_FLOOR)

    g_cost: dict[tuple[int, int, int], float] = {}
    parent: dict[tuple[int, int, int], Optional[tuple[int, int, int]]] = {}

    s0 = (start[0], start[1], init_bat)
    g_cost[s0] = 0.0
    parent[s0] = None

    open_pq = [(h(start), 0.0, s0)]
    closed: set = set()
    expansions = 0

    while open_pq:
        _, g_curr, state = heapq.heappop(open_pq)
        if state in closed:
            continue
        closed.add(state)
        expansions += 1

        x, y, bat = state

        if (x, y) == goal:
            path, node = [], state
            stops, used_units, charged_units = 0, 0, 0
            consumption = []
            while node is not None:
                px, py, level = node
                path.append((px, py))
                pnode = parent[node]
                if pnode is not None:
                    e = step_energy(px, py)
                    consumed = units(e, ROUND_CEILING)
                    charged = level - (pnode[2] - consumed)
                    consumption.append(e)
                    used_units += consumed
                    charged_units += charged
                    stops += int(charged > 0)
                node = pnode
            path.reverse()
            energy_used = math.fsum(consumption)
            return {
                "found": True,
                "path": path,
                "path_length": len(path) - 1,
                "energy_used": energy_used,
                "quantized_energy_used": used_units / SCALE,
                "quantized_energy_charged": charged_units / SCALE,
                "initial_battery_lower_bound": init_bat / SCALE,
                "final_battery_lower_bound": bat / SCALE,
                "recharge_stops": stops,
                "expansions": expansions,
                "mode": mode,
            }

        for dx, dy in NEIGHBORS_4:
            nx, ny = x + dx, y + dy
            if not in_bounds(nx, ny) or not free(nx, ny):
                continue

            e = step_energy(nx, ny)
            if not math.isfinite(e):
                raise ValueError("nonfinite step energy")
            new_bat = bat - units(e, ROUND_CEILING)
            if new_bat < 0:
                continue  # must reach station before receiving energy
            if (nx, ny) in station_set and mode == "recharge_aware":
                new_bat = min(max_bat, new_bat + charge_units)
            neigh_state = (nx, ny, new_bat)

            cost_increment = 1.0 if mode == "shortest" else (1.0 + e)
            tg = g_curr + cost_increment

            if neigh_state not in g_cost or tg < g_cost[neigh_state]:
                g_cost[neigh_state] = tg
                parent[neigh_state] = state
                f = tg + h((nx, ny))
                heapq.heappush(open_pq, (f, tg, neigh_state))

    return {"found": False, "path": None, "path_length": float("inf"),
            "energy_used": float("inf"), "recharge_stops": 0,
            "expansions": expansions, "mode": mode}


def compare_energy_modes(
    grid: np.ndarray,
    start: tuple[int, int],
    goal: tuple[int, int],
    stations: list[tuple[int, int]],
    battery: Optional[BatteryConfig] = None,
) -> list[dict]:
    """Compare shortest, energy_optimal, and recharge_aware planners."""
    if battery is None:
        battery = BatteryConfig()
    results = []
    for mode in ["shortest", "energy_optimal", "recharge_aware"]:
        r = energy_astar(grid, start, goal, stations, battery, mode=mode)
        results.append(r)
    return results
