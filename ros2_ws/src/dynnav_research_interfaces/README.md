# dynnav_research_interfaces

Custom ROS 2 message definitions for DynNav research diagnostics (typed, non-actuator).

> All messages carry *research diagnostic data only* — they are not actuator commands and must not be used for safety-critical control.

## Messages

### `MissionSnapshot`

Assembled research snapshot combining risk, return, uncertainty and grid data for one planning context. Fields:

| Field | Type | Description |
|-------|------|-------------|
| `context_id` | string | Session identifier (fixed map/base convention) |
| `frame_id` | string | Reference frame |
| `risk_sequence` / `return_sequence` | uint64 | Monotonic counters — only incremented on genuinely new observations |
| `risk_time_s` / `return_time_s` | float64 | Producer ROS clock timestamps (s) |
| `uncertainty_issued` / `uncertainty_quality_ok` | bool | Uncertainty availability flags |
| `candidates` | RouteCandidate[] | Planned route candidates |
| `free_mask` / `irreversibility` | bool[] / float64[] | Row-major grid arrays (width × height) |
| `base_row/col` / `current_row/col` | uint32 | Grid indices for base and current position |

### `RiskReturnPair`

Minimal risk/return pair for lightweight streaming. Pairs `risk_proxy` (higher = more risk) with `return_cost` (DynNav recoverability cost) and `unreachable_cost` (penalty for unreachable cells).

### `RouteCandidate`

Metrics for one candidate route: `length_m`, `min_clearance_m`, and `risk_samples[]` (normalised).

### `GridMissionSnapshot`

Extends `MissionSnapshot` with a full `risk_grid[]` (row-major float64) and goal cell for C01-based planning.

## Building

```bash
cd ros2_ws
colcon build --packages-select dynnav_research_interfaces
source install/setup.bash
```

---

## Navigation

- [DynNav project root](../../../README.md)
