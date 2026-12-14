# C05 Sentinel and C18 Shield — closed-loop LiDAR safety missions

Actual Gazebo GPU LiDAR, actual ROS 2 velocity commands, original C05 proximity/state machine and C18 instantaneous CBF filter, separate independently measured world pose for scoring. Static wall approach only. C05 uses original proximity proxy on a forward sector. C18 uses a conservative one-dimensional wall proxy in the actual 2D filter; the unicycle is constrained to straight motion. No synthetic risk time schedule, no physical trial, no general safety certification. Acceptance includes measured clearance, stop behavior, command correction, and sensor observations. A failed gate is retained, not hidden.

[Workflow](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/research-lidar-safety.yml).
