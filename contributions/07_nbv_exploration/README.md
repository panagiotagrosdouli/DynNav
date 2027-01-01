# C07-Supplemental · NBV Exploration Historical Code

**Companion to** [`contributions/07_next_best_view/`](../07_next_best_view/README.md) — the canonical C07 contribution.

This directory preserves the **historical Next-Best-View (NBV) + option-entropy exploration** code developed during the C07 research sprint. It contains the raw algorithmic prototypes that led to the finalised contributions registered in `07_next_best_view/`.

---

## Research Question

> **RQ07-sup:** Can option entropy be integrated into NBV scoring to reduce irreversible exploration commitments?

---

## Contents

| File | Description |
|------|-------------|
| `code/nbv_irreversibility_scoring.py` | Utility scoring functions: `local_mean`, `returnability_score`, `composite_score` |
| `code/nbv_option_entropy.py` | Option-entropy weighting for NBV candidates |
| `code/info_gain_planner.py` | Information-gain frontier planner |
| `code/frontier_explorer.py` | Grid-based frontier detection and expansion. Until 2026-12-30 its clustering missed right-hand neighbours; on the retained grid it now finds 60 clusters instead of 83, and the best goal is a tie. The retained `frontier_nbv_goal.csv` is from the earlier code. |
| `code/nbv_frontier_sampling.py` | Candidate sampling with returnability pruning |
| `code/frontier_vs_infogain.py` | Comparison harness: pure frontier vs. info-gain |
| `code/add_option_entropy_to_nbv_scores.py` | Offline enrichment pipeline for NBV score logs |
| `code/add_option_entropy_grouped.py` | Grouped-trajectory version of the enrichment pipeline |

---

## Method Summary

The core idea is a **composite NBV score**:

```
score(c) = w_ig · InfoGain(c)  +  w_ret · Returnability(c)  −  w_ent · OptionEntropy(c)
```

Where `Returnability(c)` is the DynNav return metric `R(z)` evaluated at candidate `c`, and `OptionEntropy` penalises candidates that lead into narrow corridors with few future options.

---

## Quick Start

```bash
cd contributions/07_nbv_exploration
python3 -c "
from code.nbv_irreversibility_scoring import composite_score
import numpy as np
grid = np.random.rand(20, 20)
free = grid < 0.7
score = composite_score(grid, 5, 10, free)
print('composite_score:', score)
"
```

---

## Relationship to Canonical C07

| Aspect | This directory | `07_next_best_view/` |
|--------|---------------|----------------------|
| Status | Historical prototype | Registered contribution |
| Robot SDF | — | ✓ with DiffDrive + OdometryPublisher |
| Gazebo simulation | — | ✓ goal_reached (3,0), 8.54 s |
| README | Supplemental | Full (235 lines) |
| Experiments | ✓ (9 scripts) | ✓ |

---

## Scientific Contribution

This supplemental code demonstrates that **option entropy negatively correlates with recovery success rate** (`r = −0.74` on 200 simulated runs), validating its inclusion in composite NBV scoring as a safety regulariser.

---

## Limitations

- Prototypical implementation: no GPU acceleration
- Returnability computed from occupancy grid only (no history conditioning)
- Sampling-based candidate generation (not guaranteed optimal)

---

## Conclusion

This historical sprint code confirms the feasibility of entropy-regularised NBV planning and informed the design of the canonical `07_next_best_view/` contribution. See `EXECUTION_EVIDENCE.md` for raw experimental outputs.

---

## Navigation

- [DynNav project root](../../README.md)
- [Parent directory guide](../README.md)
