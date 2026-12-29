import numpy as np


class PurePursuit:
    def __init__(self, lookahead=0.5):
        if not np.isfinite(lookahead) or lookahead <= 0:
            raise ValueError("lookahead must be positive")
        self.lookahead = lookahead

    def compute(self, pose, path):
        x, y, yaw = pose

        if len(path) == 0:
            return 0.0

        dists = [np.linalg.norm(np.array([px, py]) - np.array([x, y])) for px, py in path]
        # Select the first lookahead point in route order after nearest point.
        nearest = int(np.argmin(dists))
        idx = next((i for i in range(nearest, len(path)) if dists[i] >= self.lookahead), len(path)-1)
        target = path[idx]

        dx = target[0] - x
        dy = target[1] - y

        angle = np.arctan2(dy, dx)
        steering = (angle - yaw + np.pi) % (2*np.pi) - np.pi
        return steering
