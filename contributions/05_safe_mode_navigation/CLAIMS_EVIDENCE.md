# C05 — Safe Mode Navigation

## Historical synthetic benchmark only

The numerical risk reductions below concern a synthetic benchmark, not measured physical risk. See [real-recording watchdog replay](RECORDED_TIME_GAP_EVIDENCE_2026-12-11.md) for the executed actual-data evidence and its limits.

## Claim

Safe-mode navigation reduces operational risk by switching to a conservative navigation strategy when elevated risk is detected.

## Evidence

Benchmark source:

results/safe_mode_threshold_ablation_results.csv

Observed averages:

* Normal total risk: 1.2

* Safe-mode total risk: 0.4

* Risk reduction: 66.7%

* Normal maximum risk: 0.9

* Safe-mode maximum risk: 0.2

* Maximum-risk reduction: 77.8%

Trade-off:

* Distance increase: 263.6%
* Cost increase: 112.2%

## Interpretation

Safe mode consistently reduced both cumulative and peak risk exposure.

The reduction was achieved by selecting longer and more conservative trajectories.

## Supported Conclusion

The synthetic benchmark demonstrates reduction in its defined proxy risk through adaptive safe-mode behavior; real physical risk reduction is not established.

The mechanism should be interpreted as a safety-efficiency trade-off rather than a universally superior navigation policy.
