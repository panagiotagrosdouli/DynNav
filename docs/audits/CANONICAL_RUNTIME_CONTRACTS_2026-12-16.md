# Canonical runtime contracts — 2026-12-16

Base snapshot: `53b846cf2c3bc4c3397357516b86b8cdc9b25e60`. Inventory: 4,093 tracked files; 153 canonical package files. This is a targeted review of shared navigation, monitoring, ROS conversion and evaluation contracts, not full line-by-line validation of the 153 files.

- Map changes invalidate stale low-risk routes; a blocked route overrides rerouting cooldown. Returnability is rechecked for the unexecuted suffix.
- Baselines reject blocked endpoints, stale heap entries no longer inflate A* expansions, and budget-limited search reports success only after settling the goal.
- Invalid risk/trajectory data stop motion at the middleware-neutral boundary. ROS occupancy values outside the supported range are rejected. Unknown occupancy remains 0.5, not a guarantee of safe traversal.
- Empirical CVaR uses fractional tail mass rather than the mean of samples above an interpolated quantile. This changes the metric for some discrete samples; historical results are not overwritten and comparison to prior metrics requires a version-aware rerun. The independent-cell mission risk remains a proxy, not a correlated hazard probability.
- Scientific time integral remains compatible with the minimum supported NumPy version; single-point invalid trajectories are rejected.

Some occupancy and parameter checks overlap PR #463. New tests are included in unified CI. No native ROS execution, physical trials, or new recorded-data replay is asserted. Frozen V4 protocols and all existing evidence are untouched.
