# Experimental Results and Evidence Provenance

This directory stores benchmark metrics, summaries, figures, manifests and optional videos. Results must be interpreted according to their experimental provenance, rather than their file format or visual presentation.

## Evidence classification

| Evidence | Interpretation |
|---|---|
| Synthetic experiments | Algorithm behavior under specified mathematical assumptions |
| Simulator experiments | Behavior within the documented simulator and scenario |
| Hardware experiments | Observations from a documented physical setup |

A smoke test is a software execution check, not an efficacy study. None of these categories alone establishes certified safety.

## Reproduce smoke outputs

From the repository root:

```bash
python scripts/run_all.py --config configs/default.yaml --smoke --out-dir results/ci_smoke
python scripts/run_benchmarks.py --config configs/default.yaml --smoke --out-dir results/ci_benchmarks
dynnav-benchmark --config configs/benchmark.yaml --out-csv results/benchmarks/dynnav_benchmark.csv --summary results/benchmarks/summary.md
```

## Required provenance

Retain the commit SHA, command, configuration, seed, software and OS versions, scenario, planner identifier, generated files and success or explicit failure reason.

## Reporting policy

Preserve failed episodes and raw data. Generate manuscript values from traceable artifacts. Report sample sizes, aggregation methods and uncertainty where appropriate. Do not silently overwrite retained evidence.

[Evaluation protocol](../docs/EVALUATION_PROTOCOL.md) · [Reproducibility](../docs/REPRODUCIBILITY.md) · [Media assets](../assets/README.md) · [Project overview](../README.md)

---

## Navigation

- [DynNav project root](../README.md)
