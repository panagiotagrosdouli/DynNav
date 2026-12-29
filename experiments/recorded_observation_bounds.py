"""Paired route comparison on scan-derived labels, not collision outcomes."""
from collections import Counter
from numbers import Integral

import numpy as np


def observed_cells(path, later):
    """Validate labels before conversion; exclude the start, as in C03."""
    later = np.asarray(later)
    if later.ndim != 2 or not later.size or not np.isin(later, (-1, 0, 1)).all():
        raise ValueError("invalid later observation map")
    cells = []
    for x, y in path:
        if (not isinstance(x, Integral) or isinstance(x, bool | np.bool_)
                or not isinstance(y, Integral) or isinstance(y, bool | np.bool_)
                or not 0 <= x < later.shape[1] or not 0 <= y < later.shape[0]):
            raise ValueError("path outside later observation map")
        cells.append((int(x), int(y)))
    if len(cells) < 2:
        raise ValueError("route requires at least one edge")
    if any(abs(a[0]-b[0])+abs(a[1]-b[1]) != 1 for a,b in zip(cells,cells[1:], strict=False)):
        raise ValueError("nonadjacent route")
    return cells[1:]


def paired_fraction_bounds(candidate, baseline, later):
    """Exact bounds on candidate minus baseline occupied fraction.

    Unknown labels can take either 0 or 1, but a shared cell must have the
    same label on both routes in this later observation grid. These are
    identification bounds conditional on the scan labels, not confidence
    intervals or bounds on physical collision probability.
    """
    if candidate[0] != baseline[0] or candidate[-1] != baseline[-1]:
        raise ValueError("routes must share endpoints")
    a, b = observed_cells(candidate, later), observed_cells(baseline, later)
    ca, cb = Counter(a), Counter(b)
    # Integer numerator keeps shared-cell cancellation exact.
    denom = len(a)*len(b)
    lo = hi = 0
    shared_unknown = 0
    for x,y in ca.keys() | cb.keys():
        coefficient = ca[x,y]*len(b) - cb[x,y]*len(a)
        value = later[y,x]
        if value == 1:
            lo += coefficient
            hi += coefficient
        elif value == -1:
            lo += min(0,coefficient)
            hi += max(0,coefficient)
            shared_unknown += int((x,y) in ca and (x,y) in cb)
    return dict(delta_lower=lo/denom,delta_upper=hi/denom,
                shared_unknown_cells=shared_unknown,
                direction=("lower" if hi<0 else "higher" if lo>0 else
                           "equal" if lo==hi==0 else "unresolved"))
