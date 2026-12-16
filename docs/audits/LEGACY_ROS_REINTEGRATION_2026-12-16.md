# Legacy ROS research reintegration — 2026-12-16

Base inspected: [9a8f80a](https://github.com/panagiotagrosdouli/DynNav/tree/9a8f80ad69c3f2b8c6bd5ddbd86c211733ba7abc).
The older branches are not merged wholesale. Historical failures and retained
results remain unchanged. No new runtime or physical success is claimed.

## C26 — draft PR #457

The draft uses numeric ROS topic tokens in its separate-process state and pose
topics. The current main has valid topic tokens and a four-node single-process
experiment. The new independent candidate preserves that baseline, imports the
20-round four-process recurrence and original convergence threshold, uses valid
topic names and the current read-only pose bridge, verifies child process IDs
and sender state traces, and records individual failures. A completion-file
barrier only keeps agents transmitting until all have completed; it is not a
fully decentralized synchronization protocol. Both variants run separately in
the dedicated fleet job. The earlier failed job reported an agent failure or
timeout; invalid topic tokens are a concrete code defect, not independently
established as the sole runtime cause.

## C21–C22 — post-optimizer feedback

Earlier fixed-target jobs failed the timestamp-skew guard. The current shared
pilot can spend wall time training without spinning its ROS subscriptions.
After each nonfinal optimizer block, the new bounded refresh publishes zero
commands only, requires newer stamps and receipt times from all three streams,
and then reapplies the existing guard before resuming. No clearance, skew,
freshness, exclusivity, step budget or reward threshold was relaxed. This is a
candidate repair for stale feedback after compute, not a proven causal
diagnosis of the prior failure or a certified emergency stop.

## C02 — PR #447

The original separate-process DDS session evaluation is absent on inspected
main. Restore it using the current offline session evaluator. The worker
receives only three past-motion features plus query identity/time; the
evaluator retains held-out error labels locally and verifies all twelve radii
against the offline reference. Reject extra fields, invalid numbers, wrong
identities and duplicate responses. A temporary training file is removed after
the worker stops; aggregate diagnostics and transcript hashes are retained
instead of per-query labels or training rows. The transport requires fresh
native ROS validation; calibration superiority, clock/extrinsic validation and
physical autonomy do not follow from transport parity.

## Remaining older PRs and blockers

- [#446](https://github.com/panagiotagrosdouli/DynNav/pull/446):
  [dynamics_0 job](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49479698198/job/152319904056)
  rejected 479 of 480 selected scans for missing prior laser TF (one missing
  prior odometry); [lt_changes_0 job](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49479698198/job/152319904307)
  rejected all 1308 selected scans for missing prior laser TF. The canonical
  native Dingo SLAM pipeline now lives at
  [replay_native_slam.py](../../scripts/real_robot/replay_native_slam.py).
  It republishes original recorded extrinsics and explicitly derives odom TF.
  The second-session gate is not established by that one pinned recording.
  Do not relax causal alignment or invent an extrinsic to get a pass.
- [#455](https://github.com/panagiotagrosdouli/DynNav/pull/455):
  current main already includes live RGB-D training, with same-frame holdout
  rather than novel-view validation. The older failure was C22 fixed-target;
  new refresh candidate must be verified, and all 15 old paths have not been
  reconciled.
- C04 [old dedicated job](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49595358545/job/152730618687):
  leg zero passed; leg one returned action status 6 and error 105, failing
  the strict independent localization/odometry gate. No tolerance changed.
- [#240](https://github.com/panagiotagrosdouli/DynNav/pull/240) and
  [#213](https://github.com/panagiotagrosdouli/DynNav/pull/213):
  broad conflicting historical branches remain open; their full changes
  require individual reconciliation before closure. No wholesale overwrite.
- Vercel production, all pending CI jobs, complete publication release and
  physical robot trials remain separate gates.

New known-answer unit tests are synthetic regression fixtures. Native DDS,
Gazebo and held-out source replays must succeed on the new revision before
they can provide new empirical evidence.


## Follow-up from completed CI (same day)

The original PR #502 head 58c549ad63d235760993eca0c084fd64cc685464
completed 13 of 15 workflows successfully. C02 DDS stopped at a regression
test (two tests passed; the third omitted the required request argument);
the real held-out middleware replay did not execute. Supply the request
argument and preserve the same negative schema tests. Capture the revision
and dependencies before testing.

C26 dedicated simulation completed both variants. Artifact 16973389803,
SHA-256 f2c43a93ea3af26ac8a5e887eee18cdf2ba72618dde765e9f780d71cfd517dca,
contained four distinct agent PIDs (11553–11556), 20 rounds, 160 used
neighbor messages and four zero exit codes. Independent recomputation from
the agent traces confirmed every sender receipt, exact ring recurrence and
maximum final centroid error 6.271128593155909e-10 m. These are passive
Gazebo process results, not a physical swarm or BFT test.

C22 fixed-target artifact 16974786954, SHA-256
11bf2ac33c478e184e1e83535c0b33f17ab54f292658c4cde2f10f295debd803,
failed at block 1 step 0 during command transition after eight completed
training steps: odometry 52.988 s, scan 52.600 s, truth 52.936 s; 388 ms
skew exceeded the unchanged 350 ms guard. All other listed checks passed.
The original post-optimizer refresh does not prevent this active-transition
failure. A new explicitly versioned matched C21/C22 simulation variant
increases the declared LiDAR update rate from 5 Hz to 10 Hz, retains 1080
beams, the same safety gates, velocities, goal/training budgets and reward,
and requires the same hashed world and feedback protocol across the two
C22 reports. No historical run is rescored; this is a new candidate protocol,
not proof that scan loss caused the observed skew or that 10 Hz fixes it.

C03 dedicated live mission failed with error 105; final position errors
0.287583179054225 m on the original #502 job and 0.27955362870080885 m
on #504. The latter original launch log reports "Failed to make progress".
The C03 controller failure remains open; no acceptance threshold changed.
A canceled C04 job and skipped C22 comparison are not successful evidence.
