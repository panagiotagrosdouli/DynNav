# Follow-up of C04, C22 and C24

The [replicated study](../replicated/README.md) did not show three of its 26
hypotheses. This study looks at why, tries one new idea for each, and tests it
on seeds that had not been used. [Results](../../results/followup_c04_c22_c24/RESULTS.md).

The earlier verdicts stand: they concern the earlier methods and questions. The
hypotheses here are new, and were chosen after seeing that those had failed.

| | What we learned on development seeds | New idea | Method |
|---|---|---|---|
| C04 | If only cells that were used can close, another way back exists or not almost regardless of the route: a heuristic search that knew the true risk gained under 0.01. The route matters only when the way back must be short. | Ask for a round trip within an energy budget, and choose among routes by simulated closures from a calibrated risk estimate | [`budgeted_return_planner.py`](../../contributions/04_irreversibility_returnability/code/budgeted_return_planner.py) |
| C22 | When each step towards the goal is paid, the hardest stage can be learned directly, so a curriculum has nothing to add | Pay only on arrival | [`compare_sparse_ppo.py`](../../contributions/22_curriculum_rl/experiments/compare_sparse_ppo.py) |
| C24 | Disagreement between models and spread along the ray miss different errors | Add the two variances | `total_std` in [`trained_field.py`](../../contributions/24_nerf_uncertainty/trained_field.py) |

## How it was run

- `protocol.yaml` fixed the hypotheses, sample sizes, baselines and the smallest
  useful difference, and was committed (`bb7e882b`) before the final run.
- One final run counts, with no unit dropped. It replaces a first run in which
  4 of the 40 C22 units shared their test episodes with development units
  (found in review); only the C22 episode seeds changed.
- Sign-flip tests, bootstrap intervals and Holm
  correction for three tests, as in the replicated study.
- The C04 risk calibration uses 60 maps that no trial uses.

```bash
python research_experiments/followup/study.py --out /tmp/followup                        # about 35 minutes
python research_experiments/followup/study.py --out /tmp/dev --split development --units 5
```

## Limits

- C04: the "known risk" column is the same heuristic search with the true risk.
  It is a comparison, not an upper bound on what a planner could reach.
- Simulation only: small grids (C04), a point robot that does not see obstacles
  (C22) and flat scenes with one-dimensional images (C24).
- C04: the size of the map, the budget and the way cells close were chosen where
  the development runs showed most room for a planner to help.
- C22 compares against training on the hardest stage only, not against other
  ways of learning from rare rewards.

## C11 room check

The replicated study found that C11 accepted 67% of goals in the wrong room.
`validate_vlm_goal` now takes an optional `region_at` lookup. If the map puts the
waypoint in another room, or does not know the room, a person is asked.

[`study_c11.py`](study_c11.py) tests it with its own [protocol](protocol_c11.yaml),
committed before the final run (`955883e7`): 200 worlds, 5% of rooms mislabelled,
10% unlabelled, 0.3 m waypoint noise. [Results](../../results/followup_c11/summary.json).

| Goals accepted | With map | Without |
|---|---:|---:|
| Wrong room (lower is better) | 2% | 68% |
| Good (higher is better) | 69% | 87% |
| Balanced accuracy | 0.839 | 0.822 |

The gain in balanced accuracy, +0.018 [0.009, 0.026], is below the 0.02 set as
useful, and it was worse in 69 of 200 worlds. The check is for cases where going
to the wrong room costs more than asking. The rooms are simulated squares and no
vision model is involved. The lookup is off unless a map is supplied.

---

## Navigation

- [DynNav project root](../../README.md)
