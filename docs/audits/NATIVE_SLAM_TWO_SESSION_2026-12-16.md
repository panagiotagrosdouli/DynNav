# Two-session native SLAM and live mission diagnostics

Base inspected: [4b1b0b3](https://github.com/panagiotagrosdouli/DynNav/tree/4b1b0b3395a44593593d6f348ff516a9fb852db8).

## Recorded native SLAM

The earlier two-session candidate (#446) failed its prior laser-TF pairing
gate. The existing main-branch native SLAM chain instead republishes the
original recorded transforms and odometry-derived TF at original bag times;
it has separate retained evidence for dynamics_0. The new candidate extends
this implementation to two explicitly pinned recordings from
[the common source manifest](../lilocbench_common_sources.json).

| Sequence | Exact bytes | Expected original scans | Expected original odometry | Maximum replay duration |
|---|---:|---:|---:|---:|
| dynamics_0 | 38063988 | 2400 | 2328 | 300 s |
| lt_changes_0 | 103773946 | 6540 | 6347 | 900 s |

Counts come from earlier source inspection, not a new experiment. The
workflow downloads exact original bytes, verifies SHA-256, runs each sequence
in a separate native ROS2 job, retains source counts and map receipts, and
evaluates deterministic map-derived canonical A* endpoints only if replay
passes. The first sequence's artifact name and legacy receipt compatibility
are preserved. The second session is not claimed to pass yet. The longer
duration is an explicitly bounded resource allowance, not a relaxation of
sensor timing, frame, extrinsic or occupancy validation.

There is no physical DynNav actuation, independent map ground truth,
validated clock alignment, measured extrinsic calibration or generalization
claim from these read-only replays. The original source license is retained.

## Live Nav2 mission failures

The [earlier #499 workflow](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49734627345)
recorded:
- [C01](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49734627345/job/153208623249):
  FollowPath status 6, error code 105; strict independent localization/odometry gate failed.
- [C04](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49734627345/job/153208623375):
  first leg passed, but the next starting cell had no conservative
  observed-free clearance.

No controller tuning, goal selection or clearance/success threshold is
changed to turn these into passes. The new diagnostic captures the occupancy
grid and geometry before each planning attempt (including a failed return
attempt), plus the final accepted map after each action. It retains separate
raw-cell and geometry hashes, map and simulation timestamps, grid location,
occupancy and required versus observed center clearance for start/home/goal.
Clock rollback also invalidates the mission's cached map and odometry aliases.
The new tests are synthetic known-answer fixtures, not live mission evidence.

## Remaining gates

The two-session workflow and live ROS contract/mission jobs must complete.
The original C04 and C01 failures remain unresolved until an independently
reviewed protocol-valid run succeeds. The older #446 branch is not closed or
merged wholesale. This change does not establish physical navigation or
repair Vercel deployment. All historical evidence is retained.


## Verified follow-up

Both matrix jobs in [run 49738402729](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49738402729)
completed successfully. Downloaded artifacts 16972930410 and 16971882101
passed CRC and SHA-256 verification. Recomputed the grid digests and checked
all path cells and four-connected edges against the exported grids.
See the [retained two-session evidence](../../evidence/native_dingo_two_session_verified_2026-12-16.json).

| Session | Map updates | Free cells | Occupied cells | Map-derived path length |
|---|---:|---:|---:|---:|
| dynamics_0 | 165 | 50241 | 5396 | 39.50 m |
| lt_changes_0 | 441 | 57851 | 7384 | 36.00 m |

The path lengths describe different map-derived queries, not a paired
comparison. Dedicated C03 and C22 mission failures and the canceled live
mission workflow remain unresolved; successful native replay is not
closed-loop physical validation.
