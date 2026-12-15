# C03 — real recorded route-risk evaluation

Predeclared before this execution. Reuse the C00 pinned original LILocBench
bags, ground-truth poses, 20 s independent occupancy reconstructions and
numeric header association. Fit a two-history-state occupancy-rate model
on dynamics_0 only (fixed shrinkage of ten observations). Test on
lt_changes_0; both sessions are at one site and cell-window rows are correlated.
The previously observed occupancy label is a predictor; missing history uses
training prevalence. Neither probability is a calibrated accident likelihood.

For every test window with current and previous usable scan maps, sample
eight separated endpoint pairs in the largest current observed-free component
using fixed seed 20261215 + window index. Unknown and occupied cells are
blocked, point-robot only. Retain all ineligible windows. No next-window
observation is used to select endpoints, plan paths or choose hyperparameters.
Use original C03 additive A* implementation; compare shortest, geometric
proximity risk, and recorded-history risk (weight 8 for both risk methods).
All methods share the same endpoints and map. Validate path adjacency and
cost; score actual next-window scan-derived observations only after planning.
Missing/ambiguous next-window cells are unknown, never labeled safe.
Report path lengths, later occupied/free/unknown counts, and lower/upper
occupied-fraction bounds with unknown treated as all free/all occupied only
for those bounds. Retain every path and paired case; no iid inference or
superiority threshold.

This is not a new independent obstacle-ground-truth dataset, a full CVaR
optimizer, executed robot route, or calibrated collision risk. No physical
DynNav trials. Actual environmental changes may include sensor/mapping errors.
Raw original recordings are not redistributed. The source license is
CC-BY-NC-SA-4.0 as registered. [Workflow](../../.github/workflows/c03-cross-session-route-risk.yml).
