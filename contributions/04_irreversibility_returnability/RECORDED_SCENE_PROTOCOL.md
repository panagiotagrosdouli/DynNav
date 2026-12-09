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
