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

## Executed result

[Run 49477501636](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49477501636), artifact 16849503578, independently verified ZIP SHA-256 `db8a3ec0be33065fdd70735dd60aa37181c912d05028a7bcf1a5f04bbc00d6ff`. 3,822 training rows, 168 paired queries over 21 decision windows. Shortest/proximity/history: 49/18/35 routes with at least one later observed occupied cell; respective mean steps 44.4643/45.8571/44.4762, unknown cells 3229/3328/3205. Observed occupied fractions lower bounds 0.018474/0.003505/0.011643; upper bounds 0.450736/0.435488/0.440578 within the scored path-cell sets. Proximity outperformed history descriptively on these metrics; no actual collision outcome or independent safety claim. Unknowns large, correlated rows, shared site.
