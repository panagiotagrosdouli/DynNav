# Historical shared experiment utilities

Run from the repository root. These tools are used by C04, C05, C08, C09 and C10, but do not by themselves establish robot safety or independent experimental validation.

- Sequential NIS rejects invalid covariance rather than silently using a pseudoinverse; callers must handle invalid input explicitly.
- Invalid trust observations request safe mode; registration is idempotent.
- Failure memory uses (row, column) consistently with the C09 planner. One increment per distinct cell per failed episode is an explicit changed modeling convention; historical results are not recalculated.
- Minimax requests do not exceed the configured upper bound. Iteration-limited output is an upper bound, not a certified exact threshold.
- Trajectory smoothing preserves length in samples and endpoints; no collision certification. VO-derived odometry and IMU are synthetic proxies, not independent sensor data.
- CSV logger validates existing schema; coverage-derived uncertainty is a heuristic proxy.

Targeted tests: `python -m pytest tests/test_utils_cross_integration.py -q`. Historical retained evidence is untouched. Other batch scripts and calibration/visualization pipelines require further verification.
