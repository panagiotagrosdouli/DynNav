# Real ROS 2 and SLAM programme — source-bound experiments

[Real-data ledger](audits/REAL_DATA_REPLAY_2026-12-15.md) records all C00–C27
scoped dataset executions. Existing recorded ROS2 replay is distinct from
Gazebo closed-loop commissioning; neither is physical DynNav actuation.
The existing source [TF inventory](../app/data/recorded_dingo_header_tf_summary.json)
found no complete recorded odom->laser graph. Never silently invent this edge.

## New actual SLAM Toolbox replay

Two original physical Dingo LILocBench bags, dynamics_0 and lt_changes_0,
with existing pinned hashes. ROS2 Jazzy installed synchronous SLAM Toolbox,
no Gazebo. Select every fifth original scan, preserve original ranges and
headers. Read odometry and direct recorded laser TF in original bag order;
require <=100 ms prior numeric header gap and <=200 ms bag gap. Construct
odom->base_link from recorded Odometry, and base_link->scan_front_link from
recorded TF, explicitly zero-order held at original scan timestamp. This
is a reconstructed TF adapter, not an original synchronized TF tree.
Reject tilt over 5 degrees and invalid scan/pose support. Publish clock
from source scan time. No command topics, no GT pose/transform published.
At end advance only the replay clock by five seconds to drain updates.

Record actual map messages, hashes, map->odom count, estimated poses and
final map PGM/YAML/raw occupancy. Require multiple distinct maps, at least
20 pose samples and successful paired pose evaluation. After SLAM exits,
associate its exact original scan-stamp poses with public GT within 100 ms
and compare to the same causal odometry samples. Fit independent planar
rigid alignments on first 20% only; score later paired RMSE and median.
No map truth or clock/extrinsic certification, no superiority threshold.
Do not treat runtime pose outputs as a finalized globally optimized trajectory.
Source CC-BY-NC-SA-4.0, no raw bag redistribution. The derived map/report
retain source attribution and source hashes; review dataset terms before
other uses.

## Retained native replay results (2026-12-16)

[Workflow](../.github/workflows/real-ros2-slam-replay.yml);
[exact-head run 49794377078](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49794377078)
at source revision `4fdd6ec82986aac7830ff74b2fb6b67578ab357b`.
Both replay jobs completed successfully. The bounded causal history adapter
retains eligible prior transforms rather than letting a later-received future
header hide them. The 100 ms header and 200 ms receipt limits are unchanged.

| Metric | dynamics_0 | lt_changes_0 |
| --- | ---: | ---: |
| Selected original scans | 480 | 1308 |
| Accepted and published scans | 479 | 1302 |
| Missing prior odometry | 1 | 0 |
| Missing prior laser TF | 0 | 6 |
| SLAM/GT/odometry paired positions | 430 | 1226 |
| Alignment prefix / later evaluation count | 86 / 344 | 245 / 981 |
| Distinct reported map hashes | 25 | 66 |
| Later SLAM RMSE (m) | 0.711053 | 0.090451 |
| Later odometry RMSE (m) | 0.380855 | 1.888909 |
| Later SLAM median error (m) | 0.463703 | 0.083842 |
| Later odometry median error (m) | 0.344088 | 1.197600 |

Original output archives were retrieved and their SHA-256 digests, ZIP CRCs
and embedded source revision verified. Archive links and SHA-256:

- [dynamics_0 — artifact 16998487063](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49794377078/artifacts/16998487063):
  `8ed092d944b910be7af6fbb3500484799ddd07047a352073119c967fb63aea6c`.
- [lt_changes_0 — artifact 16998562427](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49794377078/artifacts/16998562427):
  `1a98ffd706d2950dc153ffef283f102fe4f354ed96b5d305aa31f1d9f2afe3ce`.

These are retained aggregate results, not a new experiment or a new bag replay
by the reviewer. SLAM has higher later RMSE than odometry in dynamics_0 and
lower later RMSE in lt_changes_0. The comparison is limited to these two
sequences and the stated alignment protocol; no universal superiority,
calibrated sensor timing, extrinsic validation or map truth is established.
The original [failed replay run 49479698198](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49479698198)
accepted zero scans in both sequences and remains historical evidence.
No simulator, GT input to the mapper or physical DynNav trial was used.
Keep the original archives before their retention expires.

No claim all contributions execute through this
SLAM graph: this is a shared upstream substrate, to be integrated separately
where the contribution uses map/pose/scan inputs. Audio/language/network/event
modalities require their own real dataset and protocol, not fabricated ROS
sensor data. Physical DynNav construction, independent emergency stop and
authorized on-site trials remain separate gates.
