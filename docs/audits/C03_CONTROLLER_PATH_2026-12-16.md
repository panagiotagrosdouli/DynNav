# C03 controller-path adaptation — 2026-12-16

The original dedicated C03 live attempts in runs
[49737213475](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49737213475)
and [49738402740](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49738402740)
failed with FollowPath status 6 / error 105; final position errors were
0.287583179054225 m and 0.27955362870080885 m respectively. The retained
controller log reported failure to make progress. The latter path alternated
horizontal and vertical 0.05 m edges; this is a plausible controller-tracking
difficulty, not a proven causal diagnosis.

Preserve the C03 belief-space grid search, original path, cost, uncertainty
and endpoints. For C03 only, a new controller representation uses the longest
valid line segment within the original route's one-cell four-neighbor corridor.
All closed grid cells intersected by each segment (including corner contacts)
must pass the existing conservative free-cell clearance gate. Resample each
segment with spacing no larger than the original resolution. The raw grid
path, anchor cells, and both geometric lengths are retained in the report.
The belief cost is not recomputed on the adapted metric trajectory and is not
a measured physical uncertainty estimate.

No controller tuning, goal selection, action result, 0.15 m final error gate,
minimum odometry displacement, or clearance threshold is relaxed. Unknown
space is not treated as free. Other contributions keep their original path
representation. This is a new simulation protocol candidate; prior failures
remain unchanged. Five new deterministic unit tests cover corner contacts,
endpoints, sample spacing, corridor restrictions and invalid paths.
Native mission verification remains required before an empirical success
claim. No physical deployment or safety certification follows.
