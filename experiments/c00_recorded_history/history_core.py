"""Observational history prediction, not action-triggered hazard inference."""
from __future__ import annotations

import numpy as np


def examples(windows, min_scans=4):
    """Use only three consecutive independently reconstructed windows.

    Labels: -1 unknown/ambiguous, 0 observed-free, 1 observed-occupied.
    At decision time the current window says free. Previous observed status
    is the history feature. Next window is exclusively an outcome label.
    All other cells are ineligible, never treated as free.
    """
    if not windows:
        raise ValueError("missing windows")
    shape = next(iter(windows.values()))[0].shape
    if len(shape) != 2 or not all(shape):
        raise ValueError("invalid grid")
    for labels, count in windows.values():
        if labels.shape != shape or not np.isin(labels, (-1, 0, 1)).all() or count < 0:
            raise ValueError("invalid window labels or counts")
    rows = []
    for t in sorted(windows):
        if any(k not in windows or windows[k][1] < min_scans for k in (t-1,t,t+1)):
            continue
        prev, cur, nxt = (windows[k][0].ravel() for k in (t-1,t,t+1))
        eligible = (prev >= 0) & (cur == 0) & (nxt >= 0)
        ids = np.flatnonzero(eligible)
        rows.extend(zip(np.full(len(ids), t, dtype=int), ids, prev[ids], nxt[ids], strict=True))
    return np.asarray(rows, dtype=int).reshape(-1,4)


def fit_predict(train, test, n_cells, strength=10.):
    """Frozen Laplace and hierarchical shrinkage probabilities.

    Both location-aware variants receive the same cell ID; the history
    variant additionally receives the preceding observed occupancy label.
    No test labels used by fitting or prediction.
    """
    if not isinstance(n_cells,int) or n_cells <= 0 or not np.isfinite(strength) or strength <= 0:
        raise ValueError("invalid model configuration")
    for a in (train,test):
        if (a.ndim!=2 or a.shape[1]!=4 or not len(a) or a.dtype.kind not in "iu"
                or np.any(a[:,1]<0) or np.any(a[:,1]>=n_cells)
                or not np.isin(a[:,2:], (0,1)).all()):
            raise ValueError("invalid examples")
    c,h,y=train[:,1],train[:,2],train[:,3]
    prior=(y.sum()+1.)/(len(y)+2.)
    count=np.bincount(c,minlength=n_cells)
    positives=np.bincount(c,weights=y,minlength=n_cells)
    p_cell=(positives+strength*prior)/(count+strength)
    hist_count=np.bincount(h,minlength=2)
    hist_positive=np.bincount(h,weights=y,minlength=2)
    p_hist=(hist_positive+strength*prior)/(hist_count+strength)
    key=2*c+h
    ch_count=np.bincount(key,minlength=2*n_cells)
    ch_positive=np.bincount(key,weights=y,minlength=2*n_cells)
    p_joint=(ch_positive+strength*np.repeat(p_cell,2))/(ch_count+strength)
    c,h=test[:,1],test[:,2]
    predictions={"global":np.full(len(test),prior),
                 "cell_only":p_cell[c],"history_only":p_hist[h],
                 "cell_and_history":p_joint[2*c+h]}
    return predictions,dict(global_probability=float(prior),
        history_counts=hist_count.tolist(),history_positives=hist_positive.tolist(),
        seen_test_cell_rows=int((count[c]>0).sum()),
        seen_test_cell_history_rows=int((ch_count[2*c+h]>0).sum()))


def scores(y,p):
    if y.shape!=p.shape or not len(y) or not np.isin(y,(0,1)).all() or not np.isfinite(p).all():
        raise ValueError("invalid prediction")
    if np.any((p<=0)|(p>=1)):
        raise ValueError("unbounded log loss")
    return dict(n=len(y),positive=int(y.sum()),brier=float(np.mean((p-y)**2)),
                log_loss=float(-np.mean(y*np.log(p)+(1-y)*np.log1p(-p))),
                mean_probability=float(p.mean()))
