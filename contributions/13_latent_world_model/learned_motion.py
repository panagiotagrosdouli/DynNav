"""Action-conditioned motion model fitted to a robot's own logs (C13).

``latent_world_model.RSSM`` has random weights and is an interface stub. This
model learns body-frame displacement from commands with ridge regression and a
recurrent velocity state, and rolls it out over an action sequence. It is
evaluated in simulation only.
"""

from __future__ import annotations

import numpy as np

DT = 0.1


def wrap(angle):
    return (angle + np.pi) % (2 * np.pi) - np.pi


def kinematic_step(pose: np.ndarray, v: float, w: float) -> np.ndarray:
    mid = pose[2] + 0.5 * w * DT
    return np.array([pose[0] + v * DT * np.cos(mid), pose[1] + v * DT * np.sin(mid), pose[2] + w * DT])


def kinematic_rollout(pose: np.ndarray, actions: np.ndarray) -> np.ndarray:
    states = [np.asarray(pose, dtype=float)]
    for v, w in actions:
        states.append(kinematic_step(states[-1], v, w))
    return np.asarray(states)


class SimulatedRobot:
    """Differential drive with actuator lag, turn slip and speed loss in turns."""

    def __init__(self, rng: np.random.Generator):
        self.turn = rng.uniform(0.8, 1.2)
        self.drive = rng.uniform(0.92, 1.03)
        self.lag = rng.uniform(0.15, 0.6)
        self.scrub = rng.uniform(0.0, 0.25)
        self.rng = rng

    def drive_log(self, actions: np.ndarray, noise: float = 0.002) -> np.ndarray:
        pose, velocity, states = np.zeros(3), np.zeros(2), [np.zeros(3)]
        for v, w in actions:
            target = np.array([self.drive * v * (1 - self.scrub * abs(w)), self.turn * w])
            velocity = velocity + self.lag * (target - velocity)
            pose = kinematic_step(pose, *velocity) + self.rng.normal(0, noise, 3)
            states.append(pose)
        return np.asarray(states)


def random_actions(rng: np.random.Generator, steps: int) -> np.ndarray:
    """Piecewise-constant speed and turn commands."""
    blocks = rng.integers(5, 15, steps)
    rows = np.column_stack([rng.uniform(0, 0.6, steps), rng.uniform(-1, 1, steps)])
    return np.repeat(rows, blocks, axis=0)[:steps]


class LearnedMotionModel:
    def __init__(self, ridge: float = 1e-3):
        self.ridge = ridge
        self.weights: np.ndarray | None = None

    @staticmethod
    def _features(velocity, action):
        v, w = action
        return np.array([1.0, *velocity, v, w, v * abs(w), abs(w)])

    @staticmethod
    def _body_velocity(states: np.ndarray) -> np.ndarray:
        step = np.diff(states, axis=0)
        turn = wrap(step[:, 2])
        mid = states[:-1, 2] + turn / 2
        return np.column_stack([np.cos(mid) * step[:, 0] + np.sin(mid) * step[:, 1], turn]) / DT

    def fit(self, logs: list[tuple[np.ndarray, np.ndarray]]) -> LearnedMotionModel:
        x, y = [], []
        for states, actions in logs:
            velocity = self._body_velocity(states)
            for k in range(1, len(actions)):
                x.append(self._features(velocity[k - 1], actions[k]))
                y.append(velocity[k])
        x, y = np.asarray(x), np.asarray(y)
        self.weights = np.linalg.solve(x.T @ x + self.ridge * np.eye(x.shape[1]), x.T @ y)
        return self

    def rollout(self, pose: np.ndarray, actions: np.ndarray, velocity=(0.0, 0.0)) -> np.ndarray:
        if self.weights is None:
            raise RuntimeError("fit the motion model before rolling it out")
        states, velocity = [np.asarray(pose, dtype=float)], np.asarray(velocity, dtype=float)
        for action in actions:
            velocity = self._features(velocity, action) @ self.weights
            states.append(kinematic_step(states[-1], *velocity))
        return np.asarray(states)
