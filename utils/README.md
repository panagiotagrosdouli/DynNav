# Shared Research Utilities (Legacy)

## Scope

Run from the repository root. These tools are used by C04, C05, C08, C09 and C10, but do not by themselves establish robot safety or independent experimental validation.

## Numerical and algorithmic contracts

- Sequential NIS rejects invalid covariance rather than silently using a pseudoinverse; callers must handle invalid input explicitly.
- Invalid trust observations request safe mode; registration is idempotent.
- Failure memory uses (row, column) consistently with the C09 planner. The original per-visit weighting is preserved, including repeated visits; invalid trajectories are rejected before mutation.
- Minimax requests do not exceed the configured upper bound. Iteration-limited output is an upper bound, not a certified exact threshold.
- Trajectory smoothing preserves length in samples and endpoints; no collision certification. VO-derived odometry and IMU are synthetic proxies, not independent sensor data.
- CSV logger validates existing schema; coverage-derived uncertainty is a heuristic proxy.

## Regression verification

```bash
python -m pytest tests/test_utils_cross_integration.py -q
```

## Evidence limitations

 Historical retained evidence is untouched. Other batch scripts and calibration/visualization pipelines require further verification.

See the [canonical research package](../dynnav/) and [evaluation protocol](../docs/EVALUATION_PROTOCOL.md).

---

## Navigation

- [DynNav project root](../README.md)
