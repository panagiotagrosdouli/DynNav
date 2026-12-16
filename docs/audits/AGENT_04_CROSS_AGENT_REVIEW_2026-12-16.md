# Agent 04 — initial cross-agent review (2026-12-16)

AI-assisted static review; no independent human peer review or test execution. Branch heads below were inspected at the listed revisions, not subsequently moving refs. All three compare against baseline `d30311f9627a68a01fcbfdcab26ecbe8fc26f185`. No changes were made to another agent's branch.

| Agent | Inspected head | Ahead | Changed files |
|---|---|---:|---:|
| 01 | `2a5869b3d76b2dd94bfc9f447ff636ba339b2452` | 6 | 6 |
| 02 | `6ffc1cabc1415010ce70ebb0e5f3a80570ab2ce7` | 6 | 4 |
| 03 | `025535c7b302f15033ad5b890111ee1395753604` | 4 | 4 |

## Agent 01 — mathematical reference and C03

[Recovery policy reference, lines 17–84](https://github.com/panagiotagrosdouli/DynNav/blob/2a5869b3d76b2dd94bfc9f447ff636ba339b2452/dynnav/recovery_policy_reference.py#L17-L84): exact integer mass recursion over static finite hidden worlds and a budget; distinguishes fixed path, adaptive policy and clairvoyant upper bound. [Tests](https://github.com/panagiotagrosdouli/DynNav/blob/2a5869b3d76b2dd94bfc9f447ff636ba339b2452/tests/test_recovery_policy_reference.py) compare against explicit policy-tree enumeration. [Spatial belief planner](https://github.com/panagiotagrosdouli/DynNav/blob/2a5869b3d76b2dd94bfc9f447ff636ba339b2452/contributions/03_belief_risk_planning/code/spatial_belief_planner.py#L21-L82) uses Pareto labels on cost and nonnegative additive trace.

**A04-004 (medium; review recommendation):** Keep static worlds, bounded integer attempt budget, no additional hazards/observations and exact known world masses explicit. The new reference is not equivalent to physical recovery or the original connectivity oracle. For C03, retain the four-neighbor unit-plus-trace model assumptions; Manhattan lower bound is not a statement about arbitrary measurement updates. Run the exact-head tests against exhaustive references. Agent 01 owns these changes; remaining changed files not fully reviewed.

## Agent 02 — forecasting and simulated faults

[C10/C12 forecast source](https://github.com/panagiotagrosdouli/DynNav/blob/6ffc1cabc1415010ce70ebb0e5f3a80570ab2ce7/contributions/10_human_language_ethics/experiments/train_navwareset_forecast.mjs#L11-L48) uses chronological train/calibration/test blocks, ridge baselines and conditional residual diffusion. CLI checks expected bytes and SHA-256 (lines 61–65); source bytes and JSON outputs not independently inspected.

**A04-005 (medium; scientific limitation):** Empirical coverage of correlated origins and five participants within one scene is not an exchangeable independent-sample guarantee; no human preference or physical collision-risk validation. Obtain scene-disjoint evaluation, scene/block-aware uncertainty and confirm original dataset license. Reproduce with `node contributions/10_human_language_ethics/experiments/train_navwareset_forecast.mjs <pinned-csv> <output-json>` (not executed).

[C26 fault replay](https://github.com/panagiotagrosdouli/DynNav/blob/6ffc1cabc1415010ce70ebb0e5f3a80570ab2ce7/contributions/26_swarm_consensus/experiments/eval_fault_delay_replay.mjs#L10-L37) uses matched generated schedules, synchronous global all-honest receipt barrier, synthetic faults. **A04-006 (medium; scope restriction):** Offline fault injection is not live transport or asynchronous BFT; coordinate range checks do not imply centroid preservation. Rerun with `node contributions/26_swarm_consensus/experiments/eval_fault_delay_replay.mjs <output-json>` and independently verify original artifact. Agent 02 owns both items.

## Agent 03 — report consistency gate

[Verifier](https://github.com/panagiotagrosdouli/DynNav/blob/025535c7b302f15033ad5b890111ee1395753604/scripts/live_nav2/verify_mission.py#L13-L39) checks revision, leg counts, map hash consistency, native-path flag, action status, final error and displacement. [Synthetic fixtures](https://github.com/panagiotagrosdouli/DynNav/blob/025535c7b302f15033ad5b890111ee1395753604/scripts/live_nav2/test_verify_mission.py) cover boundary values and selected failure modes. [Workflow](https://github.com/panagiotagrosdouli/DynNav/blob/025535c7b302f15033ad5b890111ee1395753604/.github/workflows/live-nav2-contributions.yml) calls the verifier and uploads artifacts even on failure.

**A04-007 (low; optional hardening):** The verifier intentionally checks consistency, not authenticity. A minimal fixture without platform or final-map snapshot can pass; boolean leg indices compare equal to integers in Python. Add explicit schema typing for leg IDs and decide whether platform, final-map snapshot and artifact hashes belong in the required evidence contract. Suggested command: `python -m unittest discover -s scripts/live_nav2 -p test_verify_mission.py` at Agent 03 head, not run here. Agent 03 owns changes.

## Review limits

Seven source/test files were read in full, selected workflow lines examined, changed-file lists retrieved. No other-agent JSON results, original data, hardware, complete branch diff or executed regression outcomes independently verified. These findings are review notes and acceptance criteria, not final scientific approval.
