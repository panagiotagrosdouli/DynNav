# Whole-repository quality recovery — 2026-12-16

Inspected main at [7146e9a](https://github.com/panagiotagrosdouli/DynNav/tree/7146e9a8de70700c2c0e8dd5eea326070956f133).
This is a historical GitHub Actions API and selected job-log review, not a
line-by-line inspection or a new experimental result. Counts refer to the
initial observation during this review; they are not current workflow badges.

| PR | Successful runs | Failed runs | Queued/running |
|---|---:|---:|---:|
| 489 | 13 | 0 | 0 |
| 491 | 10 | 0 | 0 |
| 492 | 13 | 1 | 1 |
| 495 | 15 | 2 | 0 |
| 497 | 4 | 0 | 4 |
| 499 | 0 | 0 | 7 |
| 500 | 0 | 0 | 3 |
| Total | 55 | 3 | 15 |

All seven PRs were merged. Merge is not proof of CI success.

## Diagnosed failures

- [C16 cross-session job](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49732398088/job/153201350943):
  publisher download timed out after 300 seconds, with 58,519,978 of
  141,839,376 bytes received. Increase bounded download allowance, retain
  retries, use partial filenames, and keep the original dataset and hash
  checks. The evaluation did not run in that job.
- [C20–C27 regression](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49732757123/job/153202518963):
  missing PyYAML during test collection. Install the declared package and dev
  extras, and defer PyTorch imports until training. No tests were scored in the
  failed job.
- [Python lint](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49732756864/job/153202518806):
  I001 and E501 in recoverability_belief.py. Correct formatting without changing
  the probability validation rules.
- [C05 older branch replay](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49480059192/job/152321064834):
  supervisor shutdown raced WaitSet creation after recorded replay. Suppress
  only RCLError with an already-invalid context; do not suppress active
  middleware errors or change risk thresholds.

## Other open PRs at inspection

| PR | State / mergeability | Remaining gate |
|---|---|---|
| [457](https://github.com/panagiotagrosdouli/DynNav/pull/457) | Draft / mergeable | Dedicated fleet failures C04, C26, C22 fixed-target; C26 agent failed or timed out |
| [455](https://github.com/panagiotagrosdouli/DynNav/pull/455) | Draft / conflicts | C22 fixed-target feedback timestamp skew |
| [447](https://github.com/panagiotagrosdouli/DynNav/pull/447) | Conflicts | C05 ROS2 shutdown race in retained job; current fix requires fresh validation |
| [446](https://github.com/panagiotagrosdouli/DynNav/pull/446) | Conflicts | Native recorded SLAM evaluation failed on both sessions |
| [240](https://github.com/panagiotagrosdouli/DynNav/pull/240) | Conflicts | 164 changed files, no returned PR workflow runs |
| [213](https://github.com/panagiotagrosdouli/DynNav/pull/213) | Conflicts | 128 changed files, historical successful runs do not establish current compatibility |

Do not merge drafts or stale conflicting branches to eliminate open-PR counts.
Do not relax C22 guard thresholds or equate simulator truth with autonomous
physical navigation.

## Structural and dependency gates

The structural audit now retains the exact checked-out Git revision and reports
missing/nonregular tracked paths and external or cyclic symlinks. Identical
source hashes are candidates for review only; independent robot wrappers and
historical versions are not deleted merely because they share content.
A separate quality workflow installs declared Python extras, records resolved
distributions, runs pip check and known-answer audit tests, and requests a
pip-audit vulnerability scan. The existing npm audit gates remain. These
checks do not cover every ROS, system, or optional ML package and do not certify
security. A full checkout is required to produce a new folder inventory.

## Selected publication consistency check

Compared the manuscript, claim matrix and evidence manifest at the inspected
revision. The primary retained 96-scenario study reports 250 paired seeds per
scenario (24,000 trials per planner), 36 improved scenarios, 96 nonworse, and
mean return-infeasibility 0.74425 vs 0.6660416667. The scenario-level difference
is -0.0782083333 with 95% bootstrap interval [-0.109, -0.0498333333].
The manuscript's rounded values agree with the manifest. The analytic
phase-boundary manifest records 75/75 matches. The retained Gazebo release
candidate records 24/24 valid trials, eight successes per planner, and no
stable comparative efficacy effect across reruns. This is a selective
cross-check, not an independent rerun or comprehensive bibliography audit.

## Release boundary

No-go for production/publication until relevant checks on a fixed revision
succeed, remaining scientific gates are reviewed, and the manuscript compiles.
The connected Vercel team did not expose a DynNav project during the previous
deployment review. Do not change unrelated projects or expose the unauthenticated
local Research API. No new physical robot experiments, data licensing clearance,
or safety certification were established by this audit.
