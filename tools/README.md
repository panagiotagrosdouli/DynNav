# Tools

Standalone CLI utilities for running, evaluating, and summarising DynNav experiments.

## Contents

| File | Purpose |
|------|---------|
| `multiseed_runner.py` | Run a benchmark script N times with different random seeds, collecting per-seed CSVs |
| `summarize_results.py` | Read a results CSV and print grouped statistics (mean, std, 95 % CI, success rate) |
| `generate_benchmark_summary.py` | Aggregate per-seed CSVs into a single summary table |
| `predictive_abort.py` | Offline inference: load a trained abort model and label a time-series log with p_fail |
| `train_abort_predictor.py` | Train a logistic/linear abort predictor from labelled log CSVs |
| `eval_predictive_abort.py` | Evaluate abort-predictor accuracy on held-out logs |
| `reshape_world_template_bench.py` | Pivot a wide-format world-template benchmark CSV to long format for plotting |
| `agent11_orchestrator_worker.py` | Worker task executor used by the agent-11 orchestration pipeline |
| `agent11_simulation_inventory.py` | Inventory available simulation targets for agent-11 |
| `agent11_c03_artifact_check.py` | Artifact integrity checks for C03 (belief risk planning) outputs |

## Usage

```bash
# Run a benchmark with 20 seeds
python tools/multiseed_runner.py \
    --script scripts/run_world_template_bench.py \
    --seeds 20 \
    --produced-csv world_template_bench.csv \
    --out results/seeds/

# Summarise results grouped by Algorithm
python tools/summarize_results.py \
    --input results/benchmark_results.csv \
    --group-by Algorithm --ci
```

---

## Navigation

- [DynNav project root](../README.md)
