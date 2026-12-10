# C17 — Exact static topology connectivity audit (2026-12-10)

## Evidence and protocol

The merged historical #237 evaluated six connected queries on the authentic 1000 x 1000 LILocBench office occupancy map. This extension checks **all unordered distinct free-cell pairs**, including disconnected pairs, with no quadratic enumeration. At preregistered tile sizes 25, 50 and 100 cells, compare dense 4-connected components with passable symmetric graph components. If n_i and m_j are the dense and graph component sizes and c_ij their intersection counts, TP = sum choose(c_ij,2), FP = sum choose(m_j,2) - TP, FN = sum choose(n_i,2) - TP, TN = choose(N,2) - TP - FP - FN. Separately verify every region is internally 4-connected, all and only real adjacent-cell transitions exist, and no duplicate passable edge occurs. Repeat after JSON reload. An exact audit requires zero FP/FN and no structural mismatch. Empty grids of free cells are treated as vacuously exact, not navigation success.

The dedicated workflow reuses the official LILocBench archive URL and historical SHA-256 checks for archive and image. Results are retained even on an audit assertion failure. Unknown cells are treated as blocked. No external data are redistributed.

## Local validation

Nine synthetic fixture tests actually passed using Python pytest with NumPy 2.3.5 and SciPy 1.17.0. Tested script Git blob ade6dfc459884edcd575017c40aed252b58b8f1a and fixture test blob 89bd016882980aef50487d6a5b688dcd04f2791d. Run from repository root with python -m pytest -q contributions/17_topological_semantic_maps/tests/test_audit_topology.py.

The new fixture tests use the same optional SciPy dependency policy as the existing geometry tests; the dedicated workflow installs SciPy explicitly. The local environment could not resolve external GitHub hosts; a full checkout and new authentic map replay have not been performed. The prior successful real-map result is preserved, not reclassified. New workflow results remain to be verified. No new authentic map numerical measurements are claimed.

## Boundaries

This is static geometric reachability, not metric shortest-path equality, footprint clearance, dynamic blockage recovery, room labeling, CLIP recognition, or robot motion. The existing synthetic semantic labels remain explicit stubs. Physical trials: zero. Real independently annotated semantic scenes and a trained or frozen visual grounding model remain required.
