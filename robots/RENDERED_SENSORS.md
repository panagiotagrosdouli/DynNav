# Actual Gazebo-rendered sensor and ROS bag pilot

This workflow commissions C01 Atlas, C05 Sentinel, C11 Iris and C23 Splat in two isolated batches. It enables real simulated LiDAR/RGB/depth rendering through Gazebo Harmonic Ogre2/EGL, bridges the configured streams to ROS 2 Jazzy, records rosbag2 and captures independent overhead scene camera PNGs. The observer is separate from the robot algorithm and its image must not be used as control input. The first and final images are actual simulator output, not drawn screenshots.

The pilot is a rendering and sensor transport check, not VLM inference, Gaussian splatting training, or physical data collection. Dataset evidence remains distinct. The official headless rendering guide is https://gazebosim.org/api/sim/8/headless_rendering.html.

[Workflow](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/research-rendered-fleet.yml). Inspect the job result, report, scene_report, raw trace CSVs, PNGs, bag metadata and sensor counts together before claiming success. Extend to all robots only after the pilot confirms rendering and recording.
