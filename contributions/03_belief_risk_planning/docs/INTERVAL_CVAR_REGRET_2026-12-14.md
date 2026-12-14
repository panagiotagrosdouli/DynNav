# C03 — Fractional spatial CVaR and interval minimax regret (2026-12-14)

This is a new optional Python finite-candidate decision module, not a replacement of historical results or a Nav2 plugin. The existing risk_tradeoff_analyzer uses a ceil-tail approximation, whereas the archived layered solver uses fractional empirical CVaR. For uniform spatial samples with n values, tail mass m=(1-alpha)n, k=floor(m), and descending scores x_(j), fractional CVaR is (sum of first k scores + (m-k)x_(k+1))/m. Equivalently minimize t + sum(max(0,x_i-t))/m over t. At alpha=0 the result is the mean. Example [0,.2,.8,1], alpha=.625: fractional value 0.933333 versus ceil-tail mean 0.9. Both are spatial scores, not distributions of stochastic collision losses.

## Interval objective and decision theorem

For a fixed route with known length L (metres), normalized per-visit score intervals [l_i,u_i], and nonnegative lambda (metres per unit risk score), let J=L+lambda CVaR. Monotonicity gives J in [L+lambda CVaR(l), L+lambda CVaR(u)]. This interval is exact on the per-route box; floating-point evaluation is numerical. Given candidate objective intervals [a_i,b_i], the regret of choosing i is J_i-min_j J_j. Maximizing over the independent objective box gives max(0, max_{j != i}(b_i-a_j)); the self comparison must be excluded. Proof: bound J_i-J_j by b_i-a_j and realize each distinct pair's extremum at a box corner. With shared map cells or correlated scores, the same expression is a conservative upper bound, not necessarily attainable. The selected candidate minimizes this upper bound, with deterministic ties on upper objective, lower objective and name. No global optimum over all possible routes is claimed.

The optional gate consumes the same structural fields as the existing C02 Packet (issued, quality_ok, radius_m, timestamp_s, horizon_s). Reject missing or stale uncertainty; filter candidates by supplied clearance >= footprint + radius; reject invalid intervals and duplicate candidate names; optionally abstain if the best regret bound exceeds a user-configured cap. The gate must be called with typed, synchronized inputs. It does not infer a calibrated risk interval from a pose radius, validate swept footprint geometry, certify stopping, or issue commands. HOLD is only a decision label. The cap and weights are design choices, not calibrated safety limits.

## Executed software validation

Local Python 3.13.5, pytest 9.0.2: 11 tests passed, including 405 comparisons against the threshold formula, 64 three-candidate boxes with corner enumeration, an independent route-score corner enumeration, invalid-input and gate tests. Test packets are synthetic SimpleNamespace fixtures implementing the C02 fields, not live ROS messages. Implementation blob: abfa39cdeb10bcf1b80459ec3eadaa1e7491cf36. Test blob: d30d3117558af5df49949dc8e4ae8f153858706a.

```bash
python -m pytest -q contributions/03_belief_risk_planning/tests/test_interval_risk.py
```

Source revision for the extension: `58faa82219dcb5cf07bc1feeb353084b266f7820`. The retained historical results are unchanged. No new raw-data replay, real-world calibration, timing benchmark, native ROS/Gazebo execution, or physical safety evidence. Next gate: produce spatial score intervals independently from held-out reference observations, retain simultaneous coverage and candidate overlap, compare nominal/minimax objective/minimax regret policies in matched trials, and integrate the typed C02 adapter only after validating map frame and timestamps.
