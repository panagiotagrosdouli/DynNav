# C00 authentic recorded observation-history ablation (protocol frozen before run)

Start the contribution-by-contribution authentic-data programme at the
publication-facing C00 mechanism. The existing [core claim](../../CORE_CONTRIBUTION.md)
is action-triggered future loss of return-connectivity. The official
[LILocBench](https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/)
dataset provides real sensor data and common-frame poses under static and dynamic
scene changes, but does **not** establish robot-action-triggered hazard labels.
Accordingly this new observational study tests only the narrower predictive
question: among currently observed-free cells, does previous occupancy evidence
help predict the next scan-derived occupancy observation?

## Protocol

- Actual mapping ground-truth poses fix a common 0.20 m grid; no test
  geometry used to choose the extent.
- Fit on the complete public dynamics_0 session, test on the distinct
  lt_changes_0 session; all five source files checked against existing
  [pinned hashes](../../docs/lilocbench_common_sources.json).
- Fresh log-odds occupancy map per 20 s window, stride five scans and ten
  beams, numeric header association to latest nonfuture GT and direct TF
  within 100 ms. Use native DynNav occupancy mapping. No cross-window
  accumulation; unknown and ambiguous cells excluded rather than labeled free.
- Require three consecutive windows with >=4 mapped scans each, previous
  decisive observation, current observed-free and future decisive observation.
  Future label is actual later scan evidence (not a synthetic closure).
- Compare global rate, cell-only rate, prior-occupancy-only rate and
  cell+history rate with fixed Beta/10-count shrinkage; fit exclusively on
  dynamics_0. Same rows for every method; report Brier and log loss, test
  support per window, overlap with training cells and all predictions.
- Stop with retained blocked result for inadequate class/history support.
  No superiority threshold or post-outcome hyperparameter selection.
  Adjacent windows/cells are dependent; no iid confidence intervals.

This is not a native C00 augmented-state planner execution, a calibrated
hazard model, real return feasibility, a causal identification experiment,
or generalization across sites. The existing controlled C00 study remains
separate. No physical DynNav trials. Data license CC-BY-NC-SA-4.0 per
registered source; raw source recordings not redistributed.

[Workflow](../../.github/workflows/c00-recorded-history.yml) runs regression
fixtures, downloads verified originals, then executes the frozen protocol.
Results pending, including potential lack of observational support.
Next C01 after reviewing this experiment and preserving its outcome.
