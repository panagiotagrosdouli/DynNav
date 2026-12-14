# C03 authentic recorded LiDAR protocol

Frozen exploratory follow-up (2026-12-10). Download and verify the original LILocBench
Dingo dynamics_0 recording; no generated scans or generated endpoints. Use causal
pose matching and direct recorded TF, retaining the strict 100 ms result and the
previously explored 200 ms TF bag window separately. Split by original scan index
at the halfway point; sample every 20th scan and every tenth beam. Build separate
prior and later occupancy maps with identical geometry. Unknown cells are blocked
in planning and never labeled free in evaluation. Compare distance-only and
occupancy-weighted A* (weight 8) on three retrospective endpoint pairs drawn
from prior recorded positions. Report all blocked queries and later scan-derived
agreement, including Brier score against decisive later map labels. No tuning
against the later segment. The later labels are not external map ground truth,
and this is one recording with unvalidated frame extrinsics and clock alignment.
There is no physical route execution or accident probability claim. This is a
recorded-data diagnostic, not validation of C03 real-world safety.
