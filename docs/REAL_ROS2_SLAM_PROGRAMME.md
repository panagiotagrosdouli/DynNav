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

[Workflow](../.github/workflows/real-ros2-slam-replay.yml). Actual native
runtime outcomes pending. No claim all contributions execute through this
SLAM graph: this is a shared upstream substrate, to be integrated separately
where the contribution uses map/pose/scan inputs. Audio/language/network/event
modalities require their own real dataset and protocol, not fabricated ROS
sensor data. Physical DynNav construction, independent emergency stop and
authorized on-site trials remain separate gates.
