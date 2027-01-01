# Troubleshooting

| What you see | Why | What to do |
|---|---|---|
| `No module named 'streamlit'` | The dashboard is an extra | `pip install -e ".[dashboard]"` |
| `No module named 'torch'` | C01, C12, C21, C22 and C24 train networks | Install PyTorch. Everything else works without it |
| `No module named 'rclpy'` | ROS 2 is not active in this terminal | `source /opt/ros/jazzy/setup.bash`. The Python planners do not need ROS |
| A dashboard page says that result files are missing | The package was installed without the repository | Clone the repository and use `pip install -e` |
| `... is a kept result; choose another output` | The program protects results that git tracks | Use another `--out`, or `--overwrite` if you mean it |
| `ValueError: start and goal must be inside the grid` | Cells are `(x, y)`, not `(row, column)` | Swap the two numbers |
| `ValueError: safe_cells ...` while replanning | The current cell is not the place to return to | Pass the original safe cells |
| A planner with many hazards stops with an error | The exact chance to return doubles its work with each active hazard | Use `commitment_cut_astar`, or raise `max_hazard_cells` and wait |
| `run.sh` refuses to start: `/clock` exists | Another simulation runs | Stop that simulation first |
| Gazebo shows a black window or stops | No graphics card | `export LIBGL_ALWAYS_SOFTWARE=1`. It is slow but works |
| `colcon build` does not find Nav2 | Nav2 is not installed | `sudo apt install ros-jazzy-navigation2 ros-jazzy-nav2-bringup` |
| Nav2 drops a goal with `Timed out` on a busy computer | It waits only 20 ms for its own servers | Raise `default_server_timeout` of `bt_navigator`, as [the door scene](../scripts/doors/build_scene.py) does |

The ROS 2 packages are built and tested with **Ubuntu 24.04, ROS 2 Jazzy and Gazebo Harmonic**. Other versions are not tested.
