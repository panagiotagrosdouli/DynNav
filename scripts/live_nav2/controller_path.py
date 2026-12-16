"""Deterministic, cell-contained corner rounding for a simulation controller.

The native four-connected plan is not replaced or rescored. Coordinates here
are in cell-center units: integer (x, y) denotes a cell center.
"""
import math
from numbers import Integral


def round_cell_path(cells):
    """Round orthogonal turns inside the original corner cell only.

    The Bezier control polygon lies within 0.4 cells of the corner center.
    Each chord between sampled curve points stays in that convex cell.
    Connecting chords lie along the original axis-aligned edges. No new
    cells are traversed. Resample to at most half a cell per segment.
    """
    cells = list(cells)
    if len(cells) < 2:
        raise ValueError("at least two native path cells required")
    if any(len(c) != 2 or any(isinstance(v, bool) or not isinstance(v, Integral)
                             for v in c) for c in cells):
        raise ValueError("expected integer cell coordinates")
    cells = [tuple(map(int, c)) for c in cells]
    if any(abs(a[0]-b[0])+abs(a[1]-b[1]) != 1 for a,b in zip(cells,cells[1:])):
        raise ValueError("native path must be four-connected")
    knots = [cells[0]]
    for a,b,c in zip(cells,cells[1:],cells[2:]):
        u = (b[0]-a[0], b[1]-a[1])
        v = (c[0]-b[0], c[1]-b[1])
        if u[0]*v[0]+u[1]*v[1] != 0:
            knots.append(b)
            continue
        entry = (b[0]-.4*u[0], b[1]-.4*u[1])
        exit = (b[0]+.4*v[0], b[1]+.4*v[1])
        for i in range(5):
            t = i/4
            knots.append(tuple((1-t)**2*entry[k]+2*t*(1-t)*b[k]+t*t*exit[k]
                               for k in range(2)))
    knots.append(cells[-1])
    points = [tuple(map(float, knots[0]))]
    for a,b in zip(knots,knots[1:]):
        n = max(1, math.ceil(math.dist(a,b)/.5))
        for i in range(1,n+1):
            t = i/n
            p = tuple(float(a[k]+t*(b[k]-a[k])) for k in range(2))
            if math.dist(points[-1],p) > 1e-12:
                points.append(p)
    points[-1] = tuple(map(float,cells[-1]))
    return points
