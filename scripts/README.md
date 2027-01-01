# Experiment Execution and Artifact Generation

This directory provides command-line entry points for research experiments, benchmarks, media generation and smoke tests.

## Execution environment

Run commands from the repository root after installing the development dependencies:

```bash
python -m pip install -e ".[dev]"
```

## Workflow catalog

| Entry point | Purpose |
|---|---|
| `run_all.py` | Configured experiment execution |
| `run_benchmarks.py` | Benchmark execution |
| `run_research_suite.py` | Research suite |
| `generate_research_assets.py` | Research media generation |
| `make_demo_gif.py` | Demonstration animation |

## Reproduce CI smoke commands

```bash
python scripts/run_all.py --config configs/default.yaml --smoke --out-dir results/ci_smoke
python scripts/run_benchmarks.py --config configs/default.yaml --smoke --out-dir results/ci_benchmarks
```

Additional documented commands:

```bash
python scripts/run_research_suite.py --out-dir results/research_suite
python scripts/generate_research_assets.py
python scripts/make_demo_gif.py
```

Inspect source and help output before using optional scripts.

## Data flow and validation

Inputs reside in [configs](../configs/README.md); generated outputs in [results](../results/README.md) and [assets](../assets/README.md). See [tests](../tests/README.md) for software verification.

Preserve nonzero exit codes for required failures. MP4 generation may require an optional codec; GIF fallback does not establish MP4 success. Clean-clone, Docker, media and ROS 2/Gazebo validation require separate verification. Synthetic artifacts are not hardware evidence.

[Reproducibility guide](../docs/REPRODUCIBILITY.md) · [Project overview](../README.md)

---

## Navigation

- [DynNav project root](../README.md)
