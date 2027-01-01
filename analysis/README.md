# Analysis

Plotting and statistical-analysis scripts for DynNav experiment results.

## Contents

### Statistical analysis

| File | Purpose |
|------|---------|
| `analyze_belief_risk_paths.py` | Analyse path-length and risk tradeoffs for belief-risk planner runs |
| `analyze_lambda_sweep_risk_length.py` | Statistical analysis of λ-sweep results (risk vs path length) |
| `analyze_learned_vs_calib_paths.py` | Compare learned-heuristic vs calibrated-uncertainty planner paths |
| `analyze_phase_transition_tau.py` / `_ta1u.py` | Analyse τ-threshold phase-transition behaviour |
| `analyze_simple_planner_results.py` | Summary statistics for simple risk-weighted planner runs |
| `analyze_statistical_validation.py` | Full statistical-validation pipeline (t-tests, effect sizes) |
| `dashboard.py` | Standalone analysis dashboard (Streamlit, separate from `app/dashboard.py`) |

### Plotting

| File | Purpose |
|------|---------|
| `plot_benchmark_comparison.py` | Bar/box comparison plots across planners |
| `plot_lambda_sweep.py` / `_tradeoff.py` | λ-sweep line and Pareto-tradeoff plots |
| `plot_belief_risk_lambda_sweep.py` | Belief-risk specific λ-sweep plot |
| `plot_boxplots_ci.py` | Box plots with 95 % CI overlay |
| `plot_ids_*.py` | Intrusion-detection scoring and cost-shaping plots |
| `plot_failure_taxonomy.py` | Pie/bar breakdown of failure modes |
| `plot_multi_robot_risk_results.py` | Multi-robot risk distribution plots |
| `plot_safe_mode_threshold_ablation.py` | Safe-mode τ ablation sweep plot |
| `plot_vo_trajectory.py` / `viz_vo_quiver.py` | Visual odometry trajectory and quiver plots |
| `viz_*.py` | Interactive visualisations (belief risk, coverage, uncertainty contours) |

## Usage

```bash
# Analyse a lambda sweep CSV
python analysis/analyze_lambda_sweep_risk_length.py

# Generate comparison bar plot
python analysis/plot_benchmark_comparison.py
```

---

## Navigation

- [DynNav project root](../README.md)
