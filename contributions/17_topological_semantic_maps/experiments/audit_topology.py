"""Exact all-pairs reachability audit for static, bidirectional C17 grid abstractions."""
from collections import Counter

import numpy as np
from scipy.ndimage import find_objects, label

CROSS = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], dtype=np.uint8)


def pairs(counts):
    return sum(int(n) * (int(n) - 1) // 2 for n in counts)


def audit(grid, regions, graph):
    """Count unordered distinct free-cell pairs; reject malformed region/edge contracts.

    False positives and negatives compare component memberships, not sampled routes.
    Only symmetric passable edges are supported by this static geometric audit.
    """
    grid, regions = np.asarray(grid), np.asarray(regions)
    if (grid.ndim != 2 or grid.size == 0 or grid.shape != regions.shape
            or not np.isin(grid, [0, 1]).all() or regions.dtype.kind not in "iu"):
        raise ValueError("Expected binary grid and matching integer region raster")
    free = grid == 0
    if np.any(regions[~free] != -1) or np.any(regions[free] < 0):
        raise ValueError("Region raster must label exactly the free cells")
    ids, inverse = np.unique(regions[free], return_inverse=True)
    ids = [int(i) for i in ids]
    if set(ids) != set(graph.nodes):
        raise ValueError("Region/node IDs differ")
    index = {node: i for i, node in enumerate(ids)}
    compact = np.zeros(grid.shape, dtype=np.int32)
    compact[free] = inverse + 1
    split_regions = []
    for i, box in enumerate(find_objects(compact), 1):
        if label(compact[box] == i, structure=CROSS)[1] != 1:
            split_regions.append(ids[i - 1])
    expected = set()
    for a, b in ((regions[:, :-1], regions[:, 1:]), (regions[:-1, :], regions[1:, :])):
        mask = (a >= 0) & (b >= 0) & (a != b)
        for u, v in zip(a[mask], b[mask], strict=False):
            expected.update(((int(u), int(v)), (int(v), int(u))))
    edges = []
    for edge in graph.edges:
        if edge.src not in index or edge.dst not in index or edge.src == edge.dst:
            raise ValueError("Invalid graph edge endpoint")
        if edge.passable:
            edges.append((edge.src, edge.dst))
    actual = set(edges)
    if any((v, u) not in actual for u, v in actual):
        raise ValueError("Static audit requires symmetric passable edges")
    parent = list(range(len(ids)))

    def root(i):
        while i != parent[i]:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for u, v in actual:
        parent[root(index[u])] = root(index[v])
    graph_components = np.array([root(i) for i in range(len(ids))], dtype=np.int64)[inverse]
    dense, n_dense = label(free, structure=CROSS)
    dense_components = dense[free]
    truth_positive = pairs(Counter(dense_components).values())
    predicted_positive = pairs(Counter(graph_components).values())
    tp = pairs(Counter(zip(dense_components, graph_components, strict=False)).values())
    total = pairs([int(free.sum())])
    fp, fn = predicted_positive - tp, truth_positive - tp
    missing, extra = expected - actual, actual - expected
    duplicates = len(edges) - len(actual)
    return {
        "free_cells": int(free.sum()), "graph_nodes": len(ids),
        "dense_components": int(n_dense), "graph_components": len(set(graph_components)),
        "unordered_distinct_pairs": total, "true_positive": tp,
        "false_positive": fp, "false_negative": fn,
        "true_negative": total - tp - fp - fn,
        "missing_directed_edges": sorted(missing), "extra_directed_edges": sorted(extra),
        "duplicate_passable_edges": duplicates, "disconnected_region_ids": split_regions,
        "exact_static_abstraction": not (fp or fn or missing or extra or duplicates or split_regions),
    }
