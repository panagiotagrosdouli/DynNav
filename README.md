# DynNav — History-Aware Autonomous Navigation

DynNav is a robotics research project for autonomous navigation in environments that can change after the robot acts.

The central idea is simple: two paths may end at the same geometric position, but their action history can leave different chances of returning safely. DynNav combines history-aware planning, risk estimation, recoverability analysis and ROS 2/Nav2 simulation.

## What I implemented

- History-conditioned safe-return planning over `(position, activated-hazard history)`.
- Exact and scalable critical-cut planning methods with explicit failure boundaries.
- Risk, recoverability and safe-return metrics with classical baselines.
- Python research code and reproducible experiment scripts.
- Native ROS 2 Jazzy/Nav2 planner integration in C++.
- Gazebo Harmonic/TurtleBot3 simulation missions with recorded trajectories and reports.
- Automated tests, evidence manifests, a Streamlit research dashboard and a project website.

## Robot simulation gallery

These are real Gazebo/RViz2 simulation recordings from the repository. They are simulation evidence, not physical-robot videos or safety certification. Click a preview to open the corresponding recorded run.

### C01 — Atlas: learned A* / Nav2

[![C01 Atlas Gazebo simulation](contributions/01_learned_astar/robot/research_video.gif)](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49654238684/artifacts/16932339002)

[C01 details and provenance](contributions/01_learned_astar/README.md) · [video metadata](contributions/01_learned_astar/robot/research_video.json)

### C03 — Aegis: belief and risk planning

[![C03 Aegis Gazebo simulation](contributions/03_belief_risk_planning/robot/research_video.gif)](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49654238684/artifacts/16933522956)

[C03 details and provenance](contributions/03_belief_risk_planning/README.md) · [video metadata](contributions/03_belief_risk_planning/robot/research_video.json)

### C04 — Odysseus: returnability and irreversibility

[![C04 Odysseus Gazebo simulation](contributions/04_irreversibility_returnability/robot/research_video.gif)](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49654238684/artifacts/16932713677)

[C04 details and provenance](contributions/04_irreversibility_returnability/README.md) · [video metadata](contributions/04_irreversibility_returnability/robot/research_video.json)

### C07 — Scout: next-best-view exploration

[![C07 Scout Gazebo simulation](contributions/07_next_best_view/robot/research_video.gif)](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49654238684/artifacts/16933978007)

[C07 details and provenance](contributions/07_next_best_view/README.md) · [video metadata](contributions/07_next_best_view/robot/research_video.json)

## Quick start

From the repository root:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev,researcher,dashboard]"
pytest -q
```

Run the interactive dashboard:

```bash
streamlit run app/dashboard.py
```

Run deterministic smoke experiments:

```bash
python scripts/run_all.py --config configs/default.yaml --smoke --out-dir results/ci_smoke
python scripts/run_benchmarks.py --config configs/default.yaml --smoke --out-dir results/ci_benchmarks
```

## ROS 2 / Nav2

ROS 2 Jazzy is optional. If it is installed:

```bash
source /opt/ros/jazzy/setup.bash
rosdep install --from-paths ros2_ws/src --ignore-src --rosdistro jazzy -r -y
colcon build --base-paths ros2_ws/src
source install/setup.bash
colcon test
```

## Project map

| Goal | Start here |
|---|---|
| Understand the research question | [`CORE_CONTRIBUTION.md`](CORE_CONTRIBUTION.md) |
| Find the code and experiments | [`docs/START_HERE.md`](docs/START_HERE.md) |
| Read the implementation map | [`docs/REPOSITORY_GUIDE.md`](docs/REPOSITORY_GUIDE.md) |
| Explore the contributions | [`contributions/README.md`](contributions/README.md) |
| Run tests | [`tests/README.md`](tests/README.md) |
| Read the paper | [`paper/dynnav_r/README.md`](paper/dynnav_r/README.md) |
| Open the website | [dyn-nav.vercel.app](https://dyn-nav.vercel.app) |

## Evidence boundary

The repository distinguishes unit tests, synthetic experiments, recorded data, simulator runs and physical-robot trials. Current videos are Gazebo/RViz2 simulation recordings. No physical-robot efficacy, general safety guarantee or universal planner superiority is claimed.

## License

Apache License 2.0. See [`LICENSE`](LICENSE).
