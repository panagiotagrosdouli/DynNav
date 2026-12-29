"""C18 conditional sampled-data safety for a 2D point-velocity model.

The command is constant over dt, obstacle displacement is bounded by speed*t,
initial obstacle-position error has a Euclidean bound, and box velocity limits
are exact. No claim for unicycle dynamics, latency or physical actuation.
"""
from __future__ import annotations

from itertools import combinations

import numpy as np


def project_velocity(desired, position, obstacles, *, radius, dt, max_axis_speed,
                     position_error, obstacle_speed):
    """Return (velocity or None, receipt). None is not a certified stop."""
    desired, position = np.asarray(desired, float), np.asarray(position, float)
    obstacles = np.asarray(obstacles, float)
    if obstacles.shape == (0,):
        obstacles = obstacles.reshape(0, 2)
    if obstacles.ndim != 2 or obstacles.shape[1] != 2:
        raise ValueError("Obstacles must have shape (N, 2)")
    scalars = (radius, dt, max_axis_speed, position_error, obstacle_speed)
    if (desired.shape != (2,) or position.shape != (2,) or not np.isfinite(desired).all()
            or not np.isfinite(position).all() or not np.isfinite(obstacles).all()
            or not all(isinstance(s, int | float | np.integer | np.floating)
                       and not isinstance(s, bool | np.bool_) and np.isfinite(s) for s in scalars) or min(radius, dt, max_axis_speed) <= 0
            or min(position_error, obstacle_speed) < 0):
        raise ValueError("Invalid bounded shield input")
    # This floating-point reference has an explicit, conservative SI input
    # domain, not a physical operating limit. It bounds subtraction, squared
    # distances and objective evaluation, and excludes extreme desired/box
    # ratios where the objective cannot reliably distinguish candidates.
    if (max(abs(float(s)) for s in scalars) >= 1e6
            or min(radius, dt, max_axis_speed) < 1e-6
            or any(np.any(np.abs(x) > 1e6) for x in (desired, position, obstacles))
            or np.max(np.abs(desired)) > 2**20 * max_axis_speed):
        raise ValueError("Input outside bounded shield numeric domain")
    # All rows represent A u >= b. A small inward margin exceeds the
    # numerical feasibility tolerance; no margin is added to the actuator box.
    a = [np.array([1., 0.]), np.array([-1., 0.]), np.array([0., 1.]), np.array([0., -1.])]
    b = [-max_axis_speed] * 4
    dists = []
    for obstacle in obstacles:
        diff = position - obstacle
        distance = float(np.linalg.norm(diff))
        if not np.isfinite(distance):
            raise ValueError("Nonfinite distance")
        dists.append(distance)
        if distance < radius + position_error or distance == 0:
            return None, dict(feasible=False, reason="initial_state_not_certified", actuation_authorized=False)
        a.append(diff / distance)
        b.append((radius + position_error - distance) / dt + obstacle_speed + 1e-8)
    a, b = np.asarray(a), np.asarray(b)
    if not np.isfinite(b).all():
        raise ValueError("Nonfinite constraint")
    candidates = [desired]
    for row, bound in zip(a, b, strict=False):
        candidates.append(desired + (bound - row @ desired) * row / (row @ row))
    for i, j in combinations(range(len(b)), 2):
        mat = a[[i, j]]
        if abs(np.linalg.det(mat)) > 1e-12:
            candidates.append(np.linalg.solve(mat, b[[i, j]]))
    # Clamp only roundoff at exact actuator bounds, then recheck all constraints.
    feasible = []
    for u in candidates:
        if not np.isfinite(u).all():
            continue
        u = np.clip(u, -max_axis_speed, max_axis_speed)
        if np.all(a @ u >= b - 1e-10):
            feasible.append(u)
    if not feasible:
        return None, dict(feasible=False, reason="bounded_constraints_infeasible", actuation_authorized=False)
    u = min(feasible, key=lambda x: float(np.dot(x - desired, x - desired)))
    lower = [min(d, d + dt * (float(row @ u) - obstacle_speed)) - position_error
             for d, row in zip(dists, a[4:], strict=False)]
    if any(not np.isfinite(v) or v < radius - 1e-12 for v in lower):
        return None, dict(feasible=False, reason="numeric_certificate_failed", actuation_authorized=False)
    margin = float(np.min(a @ u - b))
    correction = float(np.linalg.norm(u - desired))
    if not np.isfinite(margin) or not np.isfinite(correction):
        return None, dict(feasible=False, reason="numeric_certificate_failed", actuation_authorized=False)
    return u, dict(feasible=True, reason="model_conditional_sampled_interval", actuation_authorized=False,
                   min_separation_lower_bound_m=min(lower) if lower else None,
                   min_constraint_margin=margin, correction_norm=correction)
