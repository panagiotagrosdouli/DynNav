# Standalone C01–C26 robotic platforms

Each contribution has a dedicated simulated robot and directly runnable entry point.
The entry point generates its own world SDF, URDF, Gazebo bridge, Nav2 and SLAM
parameters and manifest from the existing registered robot geometry. The ROS 2
graph, staged startup and RViz2 infrastructure are reused, not 26 forked copies.
The simulation does not substitute a TurtleBot3. No physical deployment is authorized.

## Install once (Ubuntu 24.04, ROS 2 Jazzy, Gazebo Harmonic)
```bash
source /opt/ros/jazzy/setup.bash
sudo apt install ros-jazzy-rmw-cyclonedds-cpp ros-jazzy-ros-gz ros-jazzy-nav2-bringup ros-jazzy-slam-toolbox ros-jazzy-robot-state-publisher ros-jazzy-rviz2 ros-jazzy-rosbag2-storage-mcap python3-yaml python3-numpy python3-scipy python3-colcon-common-extensions
rosdep install --from-paths ros2_ws/src/dynnav_nav2_cpp --ignore-src --rosdistro jazzy -r -y
colcon build --base-paths ros2_ws/src/dynnav_nav2_cpp --packages-select dynnav_nav2_cpp
source install/setup.bash
```

From the repository root, for example:
```bash
python3 contributions/01_learned_astar/robot/launch.py
python3 contributions/02_uncertainty_calibration/robot/launch.py --headless --check-only
python3 contributions/04_irreversibility_returnability/robot/launch.py --headless --mission
```

Run only one entry point at a time in a dedicated local simulation environment.
Stop existing ROS processes on domain 76 first; the wrapper's local advisory lock
does not isolate unrelated processes or physical hardware. Never connect hardware.
The wrapper sets local discovery, domain 76, Cyclone DDS and a unique Gazebo partition.
Normal launch sends no goal; after readiness the operator may use RViz2 in simulation.
The Gazebo GUI starts separately after readiness; use a graphical session for GUI.
Ctrl-C stops the launch. `--prepare-only` only creates configuration (ROS
packages must be installed); `--check-only` runs sensor/SLAM/Nav2 readiness
then exits; `--mission` runs an existing scoped probe and exits.
The optional `--out` must be a new directory. Otherwise logs and generated files
are retained in a printed unique temporary directory.

| ID | Robot | Individual launcher | Existing mission wiring (not a new validation) |
|---|---|---|---|
| C01 | Atlas | [launch.py](../contributions/01_learned_astar/robot/launch.py) | Contribution-native navigation |
| C02 | Sigma | [launch.py](../contributions/02_uncertainty_calibration/robot/launch.py) | Baseline motion + calibration diagnostic |
| C03 | Aegis | [launch.py](../contributions/03_belief_risk_planning/robot/launch.py) | Contribution-native navigation |
| C04 | Odysseus | [launch.py](../contributions/04_irreversibility_returnability/robot/launch.py) | Contribution-native navigation |
| C05 | Sentinel | [launch.py](../contributions/05_safe_mode_navigation/robot/launch.py) | Scoped diagnostic/policy probe |
| C06 | Relay | [launch.py](../contributions/06_energy_connectivity/robot/launch.py) | Scoped diagnostic/policy probe |
| C07 | Scout | [launch.py](../contributions/07_next_best_view/robot/launch.py) | Contribution-native navigation |
| C08 | Guardian | [launch.py](../contributions/08_security_ids/robot/launch.py) | Scoped diagnostic/policy probe |
| C09 | Convoy | [launch.py](../contributions/09_multi_robot/robot/launch.py) | Baseline motion + passive-peer forecast |
| C10 | Agora | [launch.py](../contributions/10_human_language_ethics/robot/launch.py) | Scoped diagnostic/policy probe |
| C11 | Iris | [launch.py](../contributions/11_vlm_navigation_agent/robot/launch.py) | Base stack only; research mission open |
| C12 | Nimbus | [launch.py](../contributions/12_diffusion_occupancy/robot/launch.py) | Base stack only; research mission open |
| C13 | Orion | [launch.py](../contributions/13_latent_world_model/robot/launch.py) | Base stack only; research mission open |
| C14 | Socrates | [launch.py](../contributions/14_causal_risk_attribution/robot/launch.py) | Base stack only; research mission open |
| C15 | Pulse | [launch.py](../contributions/15_neuromorphic_sensing/robot/launch.py) | Live RGB to frame-derived DVS/SNN diagnostic |
| C16 | Federator | [launch.py](../contributions/16_federated_nav_learning/robot/launch.py) | Base stack only; research mission open |
| C17 | Cartographer | [launch.py](../contributions/17_topological_semantic_maps/robot/launch.py) | Live SLAM geometric graph connectivity diagnostic |
| C18 | Shield | [launch.py](../contributions/18_formal_safety_shields/robot/launch.py) | Live LiDAR point-velocity CBF shadow diagnostic |
| C19 | Hermes | [launch.py](../contributions/19_llm_mission_planner/robot/launch.py) | Base stack only; research mission open |
| C20 | Clarity | [launch.py](../contributions/20_multimodal_failure_explainer/robot/launch.py) | Base stack only; research mission open |
| C21 | Pioneer | [launch.py](../contributions/21_ppo_navigation_agent/robot/launch.py) | Base stack only; research mission open |
| C22 | Mentor | [launch.py](../contributions/22_curriculum_rl/robot/launch.py) | Base stack only; research mission open |
| C23 | Splat | [launch.py](../contributions/23_gaussian_splatting_mapper/robot/launch.py) | Base stack only; research mission open |
| C24 | Radiance | [launch.py](../contributions/24_nerf_uncertainty/robot/launch.py) | Base stack only; research mission open |
| C25 | Resilient | [launch.py](../contributions/25_adversarial_attack_simulator/robot/launch.py) | Base stack only; research mission open |
| C26 | Harmonia | [launch.py](../contributions/26_swarm_consensus/robot/launch.py) | Base stack only; research mission open |

C01 selects native ERGO; C03/C04/C07 submit contribution-native paths to
FollowPath in mission mode. C02/C05/C06/C08/C09/C10 run existing scoped
diagnostic or evaluation probes, not a proof of closed-loop research efficacy.
C11–C14, C16, C19–C26 reject mission mode instead of labeling baseline Nav2 as their algorithm.
The base stack uses baseline Nav2 for C02–C26. Missing algorithm integrations,
sensor-specific validity and physical hardware remain open. No new runtime results
are asserted by adding these launchers. See [existing evidence and scope](../scripts/dedicated_robot/README.md).

The same shared test suite checks all 26 launcher identities and generated
model contracts. CI runtime evidence is separate: [dedicated robot workflow](../.github/workflows/dedicated-robot-nav2.yml).

## Additional live research adapters (candidate, not validated yet)

C15 consumes actual simulated RGB messages, converts them to grayscale and invokes the original DVS simulator and untrained SNN. Zero events on a static scene are valid; no native event sensor or latency/accuracy claim. C17 extracts observed-free connected tile components from live SLAM, calls the native topological graph planner, and checks every component against independent grid connectivity; labels are geometric, no semantic or collision-free navigation claim. C18 transforms live LiDAR returns into the base frame, evaluates the native CBF on a reduced set of measured points and independently checks the instantaneous inequalities for hypothetical commands; no command is published or safety guarantee made. Raw/derived observations and JSON are retained. The wrapper and CI expose these probes; they are not yet runtime-verified.
