# Agent 04 — initial documentation and evidence audit

Baseline: `d30311f9627a68a01fcbfdcab26ecbe8fc26f185` (main, 2026-12-16). AI-assisted engineering review, not independent human peer review.

## Verified finding A04-001 — latest C01 simulation failure

**Severity:** high for evidence freshness; owner Agent 03 (integration), Agent 04 (documentation).
**Evidence:** [original CI job](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49753457201/job/153270307353), [existing audit](C01_CONTROLLER_REPEAT_2026-12-16.md), [PR #510](https://github.com/panagiotagrosdouli/DynNav/pull/510). The job log was independently retrieved via GitHub in this review. Its mission JSON contains `passed: false`, status 6, error 105, final error 0.11583465452526645 m and odometry displacement 0.6178721168437176 m; the controller log states "Failed to make progress". It identifies shared simulated TurtleBot3 and zero physical trials. Classification: VERIFIED_SIMULATION (failed mission, log inspection only; no independent execution or archive verification). Earlier reports are historical and remain retained.

**Correction:** add identical evidence boundaries to both root READMEs and C01 documentation. Do not equate separate final-position tolerance with mission success.

**Reproduction:** inspect the linked job log and search for `"id": "C01"` and `Failed to make progress`. For the adapted-path candidate, use the [live Nav2 workflow](../../.github/workflows/live-nav2-contributions.yml) at its exact revision, retain original and adapted paths, action status, map hashes, and all success gates. No live repeat was executed by Agent 04.

## Finding A04-002 — controller adaptation is not planner validation

**Severity:** medium; owner Agent 03. **Classification:** VERIFIED_IMPLEMENTATION (static inspection only).
[Controller adapter](../../scripts/live_nav2/controller_path.py) rejects invalid native four-connected routes, restricts segments to a one-cell orthogonal corridor, checks intersected free cells, and densifies waypoints at spacing no greater than grid resolution. The [mission source](../../scripts/live_nav2/mission.py) uses a separate representation for C01/C03, preserving native cost and points in the report. [Unit tests](../../scripts/live_nav2/test_controller_path.py) specify endpoint, clearance and corner-contact contracts. Tests were read, not run.

A previously successful C03 run cannot establish success for the changed controller representation; the logged C01 failure precedes the intervention. Do not reinterpret a synthetic fixture as a live map or assume causal proof. Retain the failed dedicated C03 run and earlier shared-platform pass separately. Suggested isolated unit command from repository root: `python -m unittest discover -s scripts/live_nav2 -p test_controller_path.py`. Not executed here.

## Finding A04-003 — mathematical and publication scope

**Severity:** medium; owner Agent 01 for mathematical changes, Agent 04 for presentation. The [oracle](../../dynnav/recoverability_belief.py) explicitly distinguishes future closure probabilities from current occupancy; its independent Bernoulli small-hazard connectivity semantics must not be generalized to arbitrary physical recovery. The [IEEE-format manuscript](../../paper/dynnav_r/main.tex) is anonymized for review; do not infer acceptance or peer-reviewed publication from formatting. No change to manuscript authorship or claims was made.

## Coverage and validation

- Recursive Git tree returned 4,261 blobs and 495 trees, not truncated. See [coverage](../DOCUMENTATION_COVERAGE.json).
- A narrow inline relative-link target scan of the eight edited documentation files against the pinned tree found zero missing targets; anchors, external links, HTML, and full Markdown syntax were not tested.
- Existing documentation workflow was inspected in part; it already includes inventory, links, assets and documented-command checks. Generated manifests and CI need checking after these changes.
- Full semantic inspection of the repository, other agents' branch diffs, full README rewrites and independent experiments remain pending.
- Local Git access failed with DNS resolution error; no local clone, clean environment, ROS build or experiment execution was possible in this session.

See [persistent agent state](../agents/AGENT_04_STATE.md).

## Subsequent evidence reconciliation (batch 11)

The initial audit above is historical. The later C03 repeat at source `601bee8e57c678f8fd1983332595cbde71bc9b93` passed on a straight route: [original job](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49753457201/job/153270307487), [retained receipt](../../evidence/c03_verified_live_repeat_2026-12-16.json). Agent 04 independently retrieved the job log and recomputed endpoint error and both path lengths. Native/controller points were identical; turning-route benefit remains open. The six existing controller-path unit tests were subsequently executed on hash-matched files and passed; see the persistent state for command and hashes. No simulation rerun or physical trial was performed.
