"""Independent Python BFS reference for the frozen C01 C++ benchmark."""
from collections import deque

import numpy as np


def shortest_distance(free, start, goal):
    """Return shortest four-connected distance, or -1 for no route.

    Inputs are a bool map (True is free) and flattened row-major indices.
    No planner predictions, native BFS output or checkpoint is consumed.
    """
    free = np.asarray(free)
    if free.ndim != 2 or free.dtype.kind != "b" or not free.size:
        raise ValueError("expected nonempty boolean free mask")
    h, w = free.shape
    flat = free.ravel()
    if not (0 <= start < flat.size and 0 <= goal < flat.size and flat[start] and flat[goal]):
        raise ValueError("invalid endpoints")
    if start == goal:
        return 0
    visited = bytearray(flat.size)
    visited[start] = 1
    queue = deque([(start, 0)])
    while queue:
        cell, distance = queue.popleft()
        y, x = divmod(cell, w)
        for neighbor in (cell-1 if x else -1, cell+1 if x+1<w else -1,
                         cell-w if y else -1, cell+w if y+1<h else -1):
            if neighbor < 0 or visited[neighbor] or not flat[neighbor]:
                continue
            if neighbor == goal:
                return distance + 1
            visited[neighbor] = 1
            queue.append((neighbor, distance+1))
    return -1
