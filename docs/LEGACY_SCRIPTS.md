# Running the older research scripts

The maintained entry points are the [contribution suite](../scripts/run_contribution_suite.py)
and the [replicated study](../research_experiments/replicated/README.md). The scripts in
`analysis/`, `core/`, `generators/`, `utils/`, `research_experiments/` and part of
`scripts/` are earlier, single-purpose programs. They still run, under two rules.

| Scripts | Working folder | Command |
|---|---|---|
| Those that read `coverage_grid*.csv` or `cluster_waypoints.csv` | A copy of `contributions/_unsorted/results` | `python <repository>/utils/vla_viz.py` |
| `research_experiments/*.py` | A folder with the files of `contributions/01_learned_astar/models` and `datasets` | `PYTHONPATH=<repository> python -m research_experiments.run_astar_comparison` |

Use a copy because the scripts write their output into the working folder and would
otherwise replace retained results.

Known limit: `heuristic_net_h32.pt` and `heuristic_net_h128.pt` contain 64-unit
layers, because an earlier version of the code ignored the requested width
([audit](../contributions/01_learned_astar/FULL_EXECUTION_AUDIT.md)).
`run_ablation_hidden.py` therefore rejects them; they are not evidence about
network width.
