# Changes

## 2027-01-02 · Twelve contributions against stronger simple methods

- **Important for every claim:** in the first series "helps" meant better than a robot that ignores the problem. Against a simple method of a few lines, **eleven of the twelve are not shown to be better**. C19 is. C09 finishes equally often, but in about half the time. 1,200 drives, protocol committed first: `results/closed_loop_strong/README.md`.

## 2027-01-02 · Second series for C12 and C23

- **Fixed:** the C23 map placed obstacles at negative coordinates one cell off. `occupied_cells()` follows the shape of each Gaussian and ignores single wrong readings.
- 1,500 new drives with a protocol committed first. **C12 now helps** (137 of 200 scenes, plain 110), but a line through the last positions of each cart does better (162). **C23 shows no benefit.** See `results/closed_loop_second/README.md`.

## 2027-01-02 · Fixes recovered from two old pull requests

Pull requests #213 and #240 held corrections, tests and evidence that never reached `main`. What was still missing is now here.

- **C10:** the message "not safe" changed nothing. It now raises the risk.
- **C05:** a cooldown of N steps blocked only N − 1. It now blocks N, and the default is 1 instead of 2, so the robot behaves as in its kept recordings.
- **C14:** causes were compared with zero, which is the worst value for an accuracy, not the healthy one.
- **C15, C25:** invalid frames and events are refused, and random parts follow a seed.
- **C16:** privacy noise was added to clipped weights, which bounds nothing. It is now added to the clipped change of each robot. The old "weighted" privacy setting is refused.
- **C18:** the plain robot and the shielded robot are now judged on the same number of samples.
- **C20:** reports printed a fixed confidence such as 0.7, and "visual analysis pending" without an image model. Both are gone.
- **C23:** the spread of merged Gaussians used a wrong formula. #213 had a different one that was also wrong.
- **Nav2 planner:** it copied the map without holding its lock for the size, so a map that grew in that moment could be read past its end. Hazards are refused when the map has changed. Driven steps may carry a frame and a time, which are then checked.
- Inputs that make no sense are refused in C03, C04, C06–C09, C12, C13, C17, C19, C24 and C25.
- Eleven robots whose code changed drove their 440 scenes again. See `results/closed_loop/RESULTS.md`.
- Evidence of November 2026 is kept in `results/audits/2026-11-12` and `results/contribution_suite/2026-11-09`.

## 2027-01-01 · One project that installs, runs and explains itself

- **Corrected:** the dashboard panels of C21 and C22 drew invented learning curves. They now show the kept trainings. Several captions of other panels claimed more than the code does, and now say what it does.
- Every contribution page shows what was measured before the interactive demonstration. Controls that did nothing now work, and a test moves every control on every page.
- New guides: `docs/PLANNERS.md`, `docs/ROS2_GUIDE.md`, `docs/TROUBLESHOOTING.md`, and a generated `docs/CONTRIBUTION_CATALOGUE.md` with inputs, outputs and needs of C01–C27.
- New comparison of eight planners on 60 random grids: `results/planner_comparison/RESULTS.md`.
- One test file checks all planners against a complete search and for invalid input. `commitment_cut_astar` can now replan with hazards that are already active.
- Benchmarks record how they were made and do not replace kept results.
- C22: the reverse curriculum existed only in name. It is implemented.
- C19, C23 and C24 were still listed as concepts only. They have code and tests, and are now listed as experimental.
- `ruff check .` covers the whole repository, and `mypy` covers the planners. Model files are loaded without running code from them.
- **Fixed:** the C++ planner checked its hazard cells before the map had arrived, and then Nav2 sometimes did not start. It now waits up to three seconds for the map. Two ROS nodes stop without an error.
- The C27 recording workflow failed since 2026-12-31 because it did not pass its RViz file. It does now.
- The ROS package `dynnav_nav2_benchmark` now names three packages that it needs.

## 2026-12-31 · Robots that drive with their own algorithm

- 19 robots that only watched their sensors in their ROS 2 missions now drive in Gazebo, and their contribution decides what they do. 760 drives, protocol committed first: `results/closed_loop/RESULTS.md`. It helped in 12 of 19. For C12, C15, C16, C17, C20, C23 and C24 no difference was shown.
- Every robot page starts with what its algorithm does in Gazebo.
- C20 can explain a failure with a causal model of the robot's own parts.

## 2026-12-31 · A Nav2 planner for doors that shut

- New C++ plugin `dynnav_nav2_cpp::DoorAwarePlanner`: it plans with what each door does to the others, and it notices when the robot has used a door. Guide: `docs/DOORS.md`.
- 60 round trips in Gazebo with Nav2, lidar and AMCL, protocol committed first. The door-aware planner came home in 14 of 15 and 15 of 15 trips, Nav2's default planner in 6 of 15 and 1 of 15. The building was drawn to contain the problem.
- Every pull request that touches the planner drives one round trip.
- Each robot C01–C26 repeated its own Gazebo mission ten times on fresh machines: 270 of 270 finished.
- The dashboard has a page to try the doors, and the publication page now carries the correction about hazard history.

## 2026-12-31 · When must a robot remember what it triggered?

- **Correction:** the 96 scenarios of the earlier paper do not show that a planner must carry hazard history. A planner without history that prices each trigger is optimal on all of them.
- New planners in `dynnav/hazard_interaction.py`: a memoryless planner, a certificate that bounds what history could still gain, and an exact history search.
- New study, protocol committed first: history adds 0.011 return probability in 800 buildings (too small to matter) and nothing in 1,000 tasks on five published maps.
- 300 Gazebo episodes in which doors really shut: the outcome matched the model every time.
- New paper in `paper/hazard_interaction`. Every number is generated from the retained results; `scripts/reproduce_interaction_paper.sh` rebuilds it.

## 2026-12-31 · Records that match the evidence

- **Deep-dive PDFs:** their evaluation tables, some with "real robot" success rates, came from no experiment. Every page now says so, and `pdfs/README.md` explains it.
- The researcher API image could not be built, because its health check used Compose syntax. It now builds in CI, and experiments run in it record their source revision.
- `docs/KNOWN_LIMITATIONS.md` still said that ROS 2, Gazebo and Docker had never run. It is rewritten, and so is the roadmap.
- 71 historical documents moved from `docs/` to `docs/studies/` and `docs/archive/`. One file name contained a colon, which stopped a checkout on Windows; a test now rejects such names.

## 2026-12-31 · New robot recordings

- C01–C26 were recorded again with the repaired wheels and a clear view of the robot, the arena and its map. All 26 missions exited 0; in the previous published set C03, C04, C22 and C26 had failed. In many missions the robot stands still and only senses.
- An attempt just before it, with the old view, had one failure: the C22 sensor-timing guard stopped the robot at 352 ms against a 350 ms limit. C27 keeps its earlier recording.
- Paper: the small gain of route choice on random grids is reported as a limit of scope.

## 2026-12-31 · New ideas for C04, C11, C22 and C24

- C22: when only arrival is rewarded, the curriculum needs 78 steps against 191 (40 of 40 pairs).
- C24: combining model disagreement with ray spread ranks depth errors better, 0.604 against 0.508.
- C04: a planner for round trips within an energy budget gains 1.4 points, too little to matter. The same search with the true risk gives the same average.
- C11: an optional room-map check cuts accepted wrong-room goals from 68% to 2%, but good goals accepted without asking fall from 87% to 69%.
- Protocol fixed before the final run; see `research_experiments/followup`.

## 2026-12-31 · Stricter evidence checks

- A mission or navigation probe now fails if the simulation clock jumps back during the attempt, so results from two simulator runs cannot be combined (from #532).
- The orchestrator refuses a merge unless the review policy lists no bypass users, teams or apps, and rejects invalid leases and changed archives (from #587 and #592).

## 2026-12-31 · Robot wheels

- All 27 robots touched the floor on the inner edge of their wheels, so wheel odometry under-reported turns by about 12%. A crowned tread brings the error to 0.04% ([measurements](results/robot_odometry/README.md)). Missions recorded before this date used the old wheels.

## 2026-12-30 · Whole-repository repair

- 46 older scripts could not find the modules they import and stopped at start; they run again, and a test now checks every script. An automatic import reordering had caused this in the planner and LiDAR safety missions.
- `utils/sweep_lambda_fused_risk.py` called a planner that no longer existed; it now uses the repository's risk-weighted A* and reproduces the retained result to floating-point precision.
- The Greek READMEs and the website show the replicated study result of each contribution. Eight READMEs show their recording in place of an empty slot.
- C19 follows "A after B", "before A, B" and exclusions; the published C19 numbers are for the earlier parser.
- The recorded-dataset loader rejects the target column as a feature, invalid splits and non-finite scaling.
- Frontier clustering in `07_nbv_exploration` missed right-hand neighbours: 83 clusters become 60 on the retained grid, and the best goal is a tie.
- Three of the four compose services started files that do not exist, and the ROS image skipped certificate checks for its package source. Both are fixed; the image build now checks the launch file.
- The RGB-D replay can use a newer recording because the retained one has expired on GitHub; its report names the recording.
- `docs/LEGACY_SCRIPTS.md` explains how to run the older scripts.

## 2026-12-30 · Replicated study of C01–C26

One registered hypothesis per contribution, tested over 5,922 paired simulated trials with Holm correction: 23 supported, three not shown (C04, C22, C24). Before the study, untrained or label-derived components of C12, C13, C16, C20, C22, C24 and C25 were replaced. C20's published perfect report score was an artifact of giving every failure the same causes; it is now 0.70. See `research_experiments/replicated/README.md`.

## 2026-12-29 · Repository audit and infrastructure

**Code quality:** 416 ruff auto-fixes across 222 files; dynnav/ core lints clean.
Added explicit `__init__.py` to `dynnav/safety`, `dynnav/simulation`, `dynnav/uncertainty`, and `dynnav/evaluation` — previously importable only as implicit namespace packages.
Fixed `setup.py` placeholder maintainer, improved `pyproject.toml` with classifiers, keywords and project URLs.

**Repository cleanup:** Removed 1 348 tracked files — `__pycache__` trees, generated log/figure directories (`logs_ablation`, `logs_benchmark`, `logs_calibration*`, `logs_ood`, `figures`, `debug`), the superseded `vercel_app/` front-end prototype, and the `_misc/` backup directory.
31 root-level research protocol documents relocated to `docs/research/`.

**Security:** Upgraded Next.js 16.4.3 → 16.5.3 in `website/` and `apps/web/` to resolve GHSA-rhh4-g77r-r9qj and GHSA-vvgp-ww4w-46vf (cache disclosure/poisoning).

**Infrastructure:** Added Docker + Dev Container configuration (`docker/ros2-gazebo.Dockerfile`, `docker-compose.ros2.yml`, `.devcontainer/devcontainer.json`), ROS 2 / Gazebo CI workflow (`.github/workflows/ros2-gazebo.yml`), and experiment scripts (`scripts/run_gazebo_dynnav_experiment.py`, `scripts/analyze_gazebo_dynnav_results.py`).

## 2026-12-14 · Offline pilots

Added LILocBench neural tie breaking, UCI grouped failure classification, model parameters, paired comparisons, audit records and bilingual scope links. Synchronized the website evidence snapshot and corrected the invalid quotient fixture.
