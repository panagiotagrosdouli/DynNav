# DynNav Ultimate — Agent 02 state

Date: 2026-12-16. Owner: Artificial Intelligence and Advanced Research.
Starting source SHA for this batch: `d30311f9627a68a01fcbfdcab26ecbe8fc26f185`.
Latest inspected main: `d30311f9627a68a01fcbfdcab26ecbe8fc26f185`.
Current isolated branch: `ultimate/agent-02-stochastic-rollout`.
Latest implementation/test commit before this state checkpoint: `19b8ee8bdb7246d6c72b25e619d40a21e2bb21fc`.
This file is the canonical resumption index on the Agent 02 branch. The
state commit itself necessarily follows the implementation SHA above.
Agent 12 alone controls integration/merge; no automatic merge, deployment,
physical actuation, purchase, or shared workflow/registry edits by Agent 02.

## Existing work and review status

- [PR #527](https://github.com/panagiotagrosdouli/DynNav/pull/527):
  C08/C09/C10/C12/C13/C16/C18/C19/C25/C26 batch. Latest inspected head
  a1c087242b6fec9377a7073582ec91b2cd527cd3, 15 queued workflows; no new
  review finding beyond the addressed terminal diffusion prior mismatch.
  Original C12 metrics superseded by corrected 48-step protocol:
  terminal alpha-bar 9.899961103059846e-7, Brier .00353829/.00589745,
  2 s threshold recall zero. V8 replay and 78 assertions passed.
  [Detailed state](https://github.com/panagiotagrosdouli/DynNav/blob/ultimate/agent-02-advanced-ai/docs/agents/02/EXECUTION_STATE.md).
- [PR #536](https://github.com/panagiotagrosdouli/DynNav/pull/536):
  C15 causal leaky event forecasting, head 92330d829a29a087cd9ec90dc5a6923189f572a1,
  seven queued workflows at inspection. 50,000 pinned events, six trained
  logistic models, 341 V8 assertions and nine held-out mutation checks.
  [Detailed state](https://github.com/panagiotagrosdouli/DynNav/blob/ultimate/agent-02-event-forecast/docs/agents/02/C15_EVENT_FORECAST_STATE.md).
- [Coordination issue #529](https://github.com/panagiotagrosdouli/DynNav/issues/529):
  C13 claim posted, session lease expires 2026-12-16T12:00:00Z or earlier
  on handoff. No new cross-owner approval was observed. Release the lease
  on submission of the focused C13 PR; do not assume other agents received
  or completed requests.

## Current batch: C13 probabilistic recorded-motion rollout

Reuse the existing body-frame alignment and residual regression through
`mrclam_motion_core.mjs`, preserving historical deterministic CLI behavior.
Re-executed the previous implementation and refactored implementation on
all ten original pinned mirror files (five groundtruth/odometry pairs);
their full result payloads matched exactly, including the historical
evidence receipt. Do not overwrite that receipt.

New experiment: 1/3/5/10 s horizons, three past groundtruth-derived
increments, last observed odometry held constant, no future velocity
measurements used as model input. Rotate five folds of three training
robots, one distinct calibration robot and one distinct test robot.
Calibration/test origins every 10 s; 719 pooled test origins per horizon.
Fit one-step history-conditioned ridge residual model on training only,
then propagate 32 sampled trajectories with centered empirical training
innovations, either pooled or divided by training median absolute velocity.
No neural latent posterior, RSSM, command intervention or online policy.
Same single shared MR.CLAM session; not independent sites or truly
independent statistical replicates. The finite-sample quantile scaling
uses calibration error/uncertainty ratios; no conformal guarantee is
claimed for these dependent data. Translation and heading are marginal
coverage, not a simultaneous safety envelope.

Source: ten pinned public mirror Git blobs and lengths as specified in
the new receipt. Original archive equivalence and redistribution terms
remain unverified. Raw data and innovation pools not committed.
No new physical trials.

| Horizon | Constant twist RMSE m | History RMSE m | Speed bootstrap raw translation coverage | Calibrated coverage | Calibrated mean radius m |
|---|---:|---:|---:|---:|---:|
| 1 s | .0142707 | .0089451 | .870654 | .923505 | .017124 |
| 3 s | .0533980 | .0377027 | .796940 | .905424 | .065558 |
| 5 s | .1095915 | .0796689 | .709318 | .902643 | .138630 |
| 10 s | .3270086 | .2595289 | .445063 | .894298 | .419616 |

At 10 s the speed-stratified energy score is .163135 m vs deterministic
history point .209311 m (paired-sample energy score estimator).
Raw heading coverage also falls to .381085, calibrated heading coverage
.920723 with mean radius 1.74029 rad. Fixed calibration-radius history
baseline translation coverage .898470 with radius .455694 m.
Retain these adverse findings: uncalibrated innovations substantially
underestimate long-horizon uncertainty; calibrated coverage is not
uniformly >= .90 and calibration radii can be large. Same-session
descriptive evidence only. No selection of method using test scores
or claim that this is a superior safety policy.

### Executed verification

1. V8 CPU: fetched source files via GitHub connector, checked exact
   Git blob IDs and byte lengths, evaluated historical old and refactored
   code and matched both to the retained original receipt bit-for-bit.
2. V8 CPU: trained and evaluated new five-fold method; initial measured
   runtime 7221 ms. Retained all fold model coefficients, innovation
   summaries, calibration/test metrics and pooled scores.
3. Reloaded committed modules and receipt. Executed receipt and motion
   assertions, re-ran full authentic-source evaluation and reproduced
   the complete result payload exactly (2089 assertions).
4. Synthetic isolation check: changed x position by 0.1*sin(timestamp)
   for all 81,877 groundtruth rows of robot 1, preserving times. In
   robot-1 test fold the training model, innovation summaries, speed
   threshold and all calibration scales/coverage stayed bitwise equal,
   while test 10 s error changed (68 assertions). This intentionally
   altered data is not a new experimental source or a benchmark result.
5. The standalone Node runner and full clean-checkout CI have not run in
   this session; no independent researcher reproduction claimed.

Exact blobs of the tested files:
- motion core: 47caead9f41aeac82d9acb386a51dd26d9110ad4
- probabilistic evaluator: 20b6d6c416d5877bb2b76a43da08783105a21f5c
- test: 223d7750f130962eba469b1b7976d82662cfdc33
- receipt: fea68aba14b434bc29570cbec1b3f4f8d79bf9b2

Reproduction (commands supplied for independent Node execution; the V8
function replay described above is what actually ran here):

```bash
node contributions/13_latent_world_model/experiments/eval_mrclam_cross_robot_rollout.mjs /path/to/MRCLAM_Dataset1 /tmp/c13-legacy.json
node contributions/13_latent_world_model/experiments/eval_mrclam_probabilistic_rollout.mjs /path/to/MRCLAM_Dataset1 /tmp/c13-stochastic.json
node --test contributions/13_latent_world_model/experiments/test_mrclam_probabilistic_rollout.mjs
```

Compare outputs with the historical receipt and
[agent02_probabilistic_rollout.json](../../contributions/13_latent_world_model/results/agent02_probabilistic_rollout.json),
excluding execution metadata and using tight floating-point tolerances
for different runtimes. Check all folds and all adverse outcomes.

## External blockers and next actions

- Scheduled hourly resumption creation was attempted via the available
  automation service, which returned `too_many_active_automations`
  (current_count 7, plan_limit 5). No scheduled task was created; no
  existing task was disabled or changed. There is no 24/7 execution
  claim. Manual or externally authorized sessions must resume from state.
- Vercel free deployment daily limit remains an Agent 05/12 issue, not
  an Agent 02 authorization to deploy or pay.
- Agent 06: review MR.CLAM source terms and independent session split,
  calibration validity and statistical evaluation. Agent 07: coordinate
  clean-checkout Node replay and CI. Agent 03: review any future native
  motion-model interface. Agent 12: review focused PR, coordinate
  acceptance and merge only after required gates; no merge by Agent 02.
- Remaining AI work: C11 visual grounding, C14 identifiable interventions,
  C16 networked federation, C20 true multimodal failure labels, C21/C22
  matched PPO and curriculum (Agent 11 shared environment), C23/C24
  independent multi-view scenes, C27 held-out positive recoverability
  examples. Do not duplicate others' active work.
- Next session: inspect this state, main, all Agent 02 PRs and issue #529;
  prioritize new review/CI failures. If unblocked, claim the next AI task
  with lease and pinned base. Preserve previous receipts. No repeated
  costly execution of unchanged verified tasks unless needed for a new
  candidate or independent reproduction.
