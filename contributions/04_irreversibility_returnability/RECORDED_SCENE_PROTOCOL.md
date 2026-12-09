# C04 recorded environmental-change protocol

Use the original [LILocBench](https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/)
mapping and lt_changes_0 sequences. The dataset authors document rearranged
furniture and boxes in the latter sequence and public base_link ground truth in
a common global frame. Cite Trekel et al., IROS 2025; CC BY-NC-SA 4.0.
First acquisition records URI, bytes and SHA-256; a subsequent independent
rerun must pin these hashes before accepting stable provenance. No raw recording
is redistributed. Both scan-derived maps use identical geometry, 20 cm cells,
every twentieth front scan, every tenth beam, nearest numeric ground truth and
recorded direct TF within 100 ms. This offline association is not a validated
clock or TF calibration. Report all five preselected mapping-trajectory anchors.
Distinguish prior free cells later observed occupied from unobserved/ambiguous
cells. Compare reachability after observed blocks only and after requiring
common observed free cells. Check C04 Dijkstra against independent BFS.
These are model-dependent graph comparisons, not evidence that the robot
triggered a closure or executed a safe return. No synthetic blockage is injected.

## First actual execution

Run 48430870784, job 148756817575, completed with 2 tests passed, 934 mapped scans and 76,025 processed beams. The complete original reports and verified log ZIP are retained in `evidence/c04_real_recorded_changes_2026-12-10.json`. All four source byte counts and hashes are now frozen in the workflow. A new independent execution is required to verify these pinned sources.
