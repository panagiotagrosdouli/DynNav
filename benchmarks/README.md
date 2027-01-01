# Benchmark Design and Comparative Evaluation

This directory defines the repository-level benchmark inventory for DynNav. It is an experimental evaluation framework, not a certification suite.

## Experimental design

| Component | Requirement |
|---|---|
| Scenarios | Explicit environment, initial state and mission objective |
| Baselines | Comparable inputs, constraints and computational budgets |
| Ablations | Isolate individual algorithmic contributions |
| Repetitions | Report seeds, trial counts and failure cases |
| Metrics | Distinguish navigation performance, modeled risk and computational cost |

The [benchmark manifest](dynnav_benchmark_manifest.yaml) records targets, baselines, metrics and readiness goals. See the [benchmark protocol](../docs/BENCHMARK_PROTOCOL.md).

## Reproduce the evaluation

Select a module from the manifest, execute its experiment script and retain the raw CSV outputs. Generate the cross-module summary from the repository root:

```bash
python tools/generate_benchmark_summary.py \
  --results 'results/**/*.csv' \
  --output docs/BENCHMARK_RESULTS_SUMMARY.md
```

## Common result schema

```csv
module_id,experiment_name,seed,scenario,method,baseline,n_trials,success_rate,collision_rate,path_length,time_to_goal,replans,mean_risk,max_risk,cvar_risk,uncertainty_integral,intervention_rate,compute_time_ms
```

Module-specific extensions are permitted. Record units, denominators and missing-value conventions. Do not pool incompatible scenarios or treat repeated deterministic runs as independent samples.

## Interpretation

Report uncertainty intervals and effect sizes where the experimental design supports them. Modeled collision and risk metrics do not establish physical safety. Preserve negative results and distinguish synthetic, simulator and hardware evidence.

[Research overview](../README.md) · [Results and provenance](../results/README.md)

---

## Navigation

- [DynNav project root](../README.md)
