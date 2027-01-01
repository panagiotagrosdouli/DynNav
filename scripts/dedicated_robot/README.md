# Dedicated contribution robots — ROS 2 Jazzy / Gazebo Harmonic

This source-tree launch builds on the actual C01–C26 SDF models, **not TurtleBot3**.
One model per isolated ROS graph. It generates a primitive-geometry URDF, wheel
joint state bridge, scan/IMU and wheel odometry interfaces, TF, conservative
circular footprint, SLAM and Nav2 configuration. Robot origin/odometry and
sensor frame conventions require runtime verification. Models without LiDAR
receive an explicitly declared extra simulated LiDAR in the generated navigation
variant; original SDFs remain unchanged. RGB/depth are simulation images, not
calibrated physical sensors. No ground-truth odometry feeds navigation.
URDF is not mechanical CAD.

The live SLAM exploration vertical slice is documented in [FRONTIER_EXPLORATION.md](FRONTIER_EXPLORATION.md). It selects conservative reachable frontier approach cells from the actual `/map` and sends only Nav2 `NavigateToPose` goals; it never publishes `/cmd_vel` or consumes ground truth.

C01 selects the native learned ERGO plugin. C02–C26 select the existing Nav2
baseline **only for base-stack commissioning**, not as a substitute for their
research algorithms. Each still needs its contribution-specific adapter, mission
and evidence. C27 is theory, not a 27th robot. Physical manufacture, electronics,
motor firmware and physical safety validation are not provided.

## Wheel contact and odometry

Until 2026-12-31 the 45 mm wide wheels touched the floor only on their inner
edge. The real track was then narrower than the configured 0.365 m, and wheel
odometry under-reported turns by about 12% in every robot. The tread is now a
6 mm crown at full radius with shoulders 3 mm lower, so contact is on the wheel's
centre line. Size, look, mass and the configured track are unchanged.

`python3 scripts/dedicated_robot/odometry_check.py` turns and drives each robot in
Gazebo and fails if odometry differs from true motion by more than 1%. Results
before and after are in [`results/robot_odometry`](../../results/robot_odometry/README.md).
Missions recorded before this date used the old wheels; do not pool them with new ones.

## Isolated simulation reproduction

```bash
source /opt/ros/jazzy/setup.bash
source install/setup.bash
export ROS_DOMAIN_ID=76 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
python3 scripts/dedicated_robot/build.py --id C01 --out /tmp/atlas-dedicated \
  --nav2-params "$(ros2 pkg prefix nav2_bringup)/share/nav2_bringup/params/nav2_params.yaml" \
  --slam-params "$(ros2 pkg prefix slam_toolbox)/share/slam_toolbox/config/mapper_params_online_sync.yaml"
ros2 launch "$PWD/scripts/dedicated_robot/dedicated.launch.py" bundle:=/tmp/atlas-dedicated rviz:=True
```

In a separate sourced terminal, with the same isolated simulation environment:

```bash
python3 ros2_ws/src/dynnav_bringup/scripts/start_staged_simulation.py --simulation-only --out /tmp/atlas-startup.json
python3 ros2_ws/src/dynnav_bringup/scripts/probe_live_slam.py --out /tmp/atlas-readiness.json
```

The launch itself sends no motion goal. The CI now attempts isolated readiness
for all 26 models, followed by a strict native NavigateToPose mission on C01
and actual contribution-native FollowPath missions on C03/C04/C07. Those use
the actual dedicated SDF, its conservative bounding radius and base_footprint.
Other IDs retain base-stack readiness only. Explicit Cyclone DDS and a
read-only lifecycle manager response gate are proposed to address initialization
timeouts; the old failures remain evidence. No physical deployment is authorized.

## First dedicated runtime evidence

All 26 generation contracts passed at source de817a41e4903a297df0389c5b440a904e98f368.
[Dedicated C11 Iris](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49354609501/artifacts/16792531301)
passed real Gazebo, scan/odometry/TF, live SLAM and Nav2 lifecycle readiness;
no motion goal was sent, no VLM inference claim.
[Dedicated C01 Atlas](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49354609501/artifacts/16791208869)
passed sensors and live SLAM but timed out at navigation lifecycle startup;
no motion or planner execution claim. These are first-attempt results,
not evidence of the newly proposed changes.

## Dedicated C01/C03 readiness and map coverage failure

The exact merged source `6712c376f83cfce113327e008226ca9183c83252` passed
actual staged navigation lifecycle and readiness on both
[Atlas C01](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49356219608/artifacts/16792358340)
and [Aegis C03](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49356219608/artifacts/16794225125).
Both missions stopped before sending a motion goal: C01 found no eligible
observed-free corridor; C03 start lacked conservative clearance. Downloaded
occupancy arrays were identical in cell counts: 118 x 118, 358 free, 2 occupied,
13,564 unknown, at 0.05 m resolution. The maximum distance-transform clearance
to a nonfree cell was 0.3905 m on the archived grid. The C03 controller readback
matched all four required parameters. This is a map-coverage limitation, not
evidence of a planner failure or a successful mission.

The new **simulation-only** sensor variant uses 1080 horizontal rays in the
existing LiDAR geometry rather than 180 (or the explicitly added LiDAR for
camera-only models). Source SDF files remain unchanged. The generator records
original and new sample counts. The audit requires 20 received scans, distinct
timestamps, the expected ray count and valid range returns; the observed map
coverage is retained separately. This does not classify unknown cells as free,
change the SLAM min_pass_through setting, shrink clearance, or weaken action
success gates. Denser scans are a testable hypothesis, not a verified remedy.
C01/C03/C04/C07 motion attempts additionally retain original MCAP bags.

## Observed dedicated closed-loop missions with 1080-ray LiDAR

Independent archive inspection, 2026-12-14, source
`f65e70876fd0f2f0f57b7d34060b1b3db8d594b3`, run
[49357881361](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49357881361).
All three downloaded ZIP SHA-256 digests match the GitHub artifact digests.
Each measured 20 scans of 1080 samples and the same early observed map
(118 x 118, 0.05 m resolution; 8,758 free, 249 occupied, 4,917 unknown).
Earlier 180-ray run had 358 free cells; this is a measured observation, not a
controlled causal estimate across randomized repeated runs.

| Robot | Strict mission result | Final map error | Odometry displacement |
|---|---|---:|---:|
| C01 Atlas | NavigateToPose status 4, error 0; PASS | 0.084577 m | 0.780677 m |
| C03 Aegis | FollowPath status 4, error 0; PASS | 0.099479 m | 0.787284 m |
| C04 Odysseus outward | FollowPath status 4, error 0; PASS | 0.096108 m | 0.790596 m |
| C04 Odysseus return | FollowPath status 6, error 105; FAIL | 0.175206 m | 0.685784 m |

C01 external goal-selection BFS cost was 16; first actual native learned
planner trace reported cost 16, 17 expansions, 50 neural calls and 1.033 ms.
Seven native learned planner traces were retained. External snapshot identity
with internal search is not established by that comparison. C03 belief
planner cost 36.96, 443 expansions, additive uncertainty 0.5 (not calibrated).
C04 remains a failed two-leg mission (1/2), static-map declared zero additional
irreversibility risk; this is not a test of changing topology. Controller logs
report failure to make progress on the return. No threshold was relaxed.

| Archive | SHA-256 |
|---|---|
| [C01](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49357881361/artifacts/16797415018) | `41307f6feed0f94ec639a9d7c3cfa5ef4fed7b5c4e754a0ce19e4fd5ab6dfadb` |
| [C03](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49357881361/artifacts/16797725335) | `3a0613186b872ea651a43717d6df57d7c68e472448f105623f1decdc0bfe1398` |
| [C04](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49357881361/artifacts/16797350165) | `c3eb08530ebceacf7e894c767b8428e99246d8335d07226953c584706980c5b3` |

**Evidence boundary:** all three jobs were cancelled after the mission reports
were written. The recorded MCAP streams lack both final magic and recorder
metadata.yaml. They are incomplete recordings, not validated complete ROS bags.
The mission JSON and planner logs independently support the scoped outcomes
above, not a passing overall CI job, independent world-pose verification,
comparative speed/safety claims or physical trials.

The new foreground recording supervisor starts separate process groups, waits
for common-topic subscriptions, bounds mission time and recorder shutdown,
retains failures, and requires metadata, per-topic positive counts, matching
total counts and closed MCAP framing before a job can pass. It never uses an
unbounded shell wait for the bag process. The default PR matrix is limited to
C01/C03/C04/C07 to prioritize the failed mission/evidence gates; manual dispatch
still supports all 26. The new recorder requires actual ROS runtime verification;
its unit fixtures do not prove MCAP contents or real ROS signal handling.

## Verified repeat: four dedicated missions and complete recorder shutdown

[Run 49365158276](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49365158276), exact
source `c78f23340b277b180b2b50a07566bf6c98529064`, all five jobs passed.
All four ZIPs were independently downloaded and checked against the GitHub
SHA-256 digests; internal metadata and MCAP hashes match recording.json.
Each report has action status 4, error 0, and a passing original motion gate.
All recorders exited by SIGINT with exit code 0; this is hash/framing/metadata
verification, not independent decoding of every ROS message.

| Model | Legs | Final map error (m) | Odometry displacement (m) | Bag messages | cmd_vel | Path messages |
|---|---:|---|---|---:|---:|---:|
| [C01 Atlas](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49365158276/artifacts/16797626112) | 1/1 | 0.091641 | 0.765625 | 2697 | 130 | 7 |
| [C03 Aegis](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49365158276/artifacts/16798501523) | 1/1 | 0.097849 | 0.796781 | 4127 | 204 | 1 |
| [C04 Odysseus](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49365158276/artifacts/16796039329) | 2/2 | 0.091438, 0.093445 | 0.786728, 0.690246 | 5736 | 289 | 2 |
| [C07 Scout](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49365158276/artifacts/16796156888) | 1/1 | 0.099115 | 0.643488 | 2651 | 128 | 1 |

C01 retained seven native learned traces (initial cost 16, 17 expansions,
50 neural calls); C03 remains an additive belief model, C04 is a static-map
return (both legs passed), and C07 uses unknown-cell neighborhood count as
its information proxy, not measured visibility or a complete exploration
mission. No comparative superiority or physical trial is established.

## C05 dedicated live diagnostic candidate

The next PR isolates C05 as its default matrix target while manual dispatch
still supports all 26. The probe forwards actual Sentinel /scan messages to
the existing C05 ROS supervisor on /c05/scan. It tests startup missing-input
diagnostics, actual observation risk, a deliberate pause of only the
diagnostic relay while the original simulated scan continues, arrival-time
watchdog stop diagnostics and resumption. It does not publish /cmd_vel,
alter navigation sensors, change C05 thresholds, or claim a measured
physical stop. The native supervisor's arrival-time freshness is not
source timestamp freshness; lower-decile proximity is not calibrated risk.
Verified PASS on exact source `ead630ea4a4758bddf0d5f631ad61bb36913f1c8`,
[run 49367171221](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49367171221),
[artifact 16798103638](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49367171221/artifacts/16798103638).
Downloaded ZIP SHA-256 verified: `ecb714ab3ea2f73ea11cdf3154857b83c852bd28240a13d830966542a77d5b02`.
All nine checks passed; 39 original scans, 24 forwarded scans, 26 diagnostic
messages, all three supervisor states observed. Arrival-timeout diagnostic
received 2.012266 s after pausing relay; supervisor exited with SIGINT/0.
This is not a measured braking time or source timestamp freshness.

## C02 and C06 dedicated evaluation candidates

C02 Sigma: a separate read-only evaluation bridge subscribes to the existing
Gazebo world-pose stream; it never feeds TF, SLAM, or Nav2. A baseline Nav2
short goal uses the existing conservative observed-free clearance gate.
The evaluation associates unique odom/world stamps, uses radial displacement
from the first matched pair, a declared untrained error-scale proxy
(0.01 m + 0.05 times displacement), and the native C02 GlobalScaleCalibrator
on the first half of the post-motion interval. Reports raw versus scaled
coverage and absolute-error calibration on the later half, with raw poses.
The comparison is not localization covariance calibration, independent
session generalization, or a certified pose transform. Success means
execution and evaluation completed, not an improvement threshold.

C06 Relay: the native resources ROS node receives explicitly modeled constant
23 W idle load at 12 V using actual simulator odometry timestamps.
Data mode is synthetic_middleware. No battery or Wi-Fi sensor is assumed,
no fabricated RSSI. The probe verifies initial absence, energy integration
against power times covered time, stale-data suppression, gap detection,
resumption, and persistent RSSI absence. No velocity command, measured
energy, or resource-feasible mission claim. Previous recorded real RSSI
evidence remains separate. These new runtime checks await CI.

The PR targets C02/C06; all 26 remain available through manual dispatch.

## Verified C02/C06 execution and retained negative result

Exact source `9b94547f448c04c8176f7887936d2b66d08b954a`,
[run 49373396253](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49373396253):
both jobs passed, archives downloaded and SHA-256 verified.

- [C02 Sigma](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49373396253/artifacts/16799709313):
  SHA-256 `48bf52727ceae667f817faa30743bbabf38337659209b6904410a833eaf9a399`.
  Baseline Nav2 succeeded (status 4/error 0, terminal map error 0.099884 m).
  140 unique odom/world pairs; maximum header mismatch 0.052 s; 103 evaluated
  pairs, fit 51 and later test 52. Test absolute displacement residual mean
  0.000849218 m. Raw versus scaled magnitude-proxy ECE 0.045181896 vs
  0.000433394 m, but 1x coverage **100% vs 0%**, and 2x coverage **100% vs
  65.38%**. The scale fit strongly undercovers later observations. Execution
  passed; calibrated uncertainty or generalization did not. No covariance
  or physical sensor calibration claim.
- [C06 Relay](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49373396253/artifacts/16801825546):
  SHA-256 `592e6d8a3ab00a809bc4e8baae2ba70cccd14fc8d8bcbc25172eb9918fbcbfa0`.
  Seven checks passed, 110 actual odometry observations, 22 telemetry
  reports, 13 valid model integration intervals, 2.704 s covered,
  one gap, 0.017275555 Wh at a declared constant 23 W load. Dropout
  observed in 1.999921 s; RSSI absent. This is modeled energy, not measured
  battery use or radio performance.

## C08/C09/C10 next scoped integration

C08 Guardian: 30 actual stationary front scan summaries; first ten establish
a median reference, remaining 20 feed the existing two-sided CUSUM with a
fixed 0.05 m design scale. Report live alarms without treating them as attack
labels. Separate benign scalar residual fixtures verify detector and response
policy transitions. No altered sensor messages, offensive tests, mitigation
actuation or detection efficacy claim.

C09 Convoy: two distinct Gazebo instances of the C09 model, primary baseline
Nav2 short goal and passive peer. Separate evaluation-only common-world pose
bridge, no truth feedback to navigation and no command bridge for peer.
Existing proximity forecast core runs on half-second latest-prior pairs and
compares one-second predictions against later observed separation. Both
persistence and velocity forecast errors are retained; no superiority gate,
distributed localization, coordinated control or collision-free guarantee.

C10 Agora: a declared static person-sized cylinder fixture is added to the
world; actual front LiDAR surface range feeds the native human-aware policy.
Its semantic identity is supplied by the scenario, not inferred. Separate
no-go, uncertain instruction, missing context and far counterfactual cases
exercise policy outputs without actuation or human subjects.

The default PR matrix targets C08–C10; manual dispatch retains all 26.
These new integrations require runtime validation.

---

## Navigation

- [DynNav project root](../../README.md)
- [Parent directory guide](../README.md)
