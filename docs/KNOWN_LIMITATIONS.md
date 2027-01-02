# Known limitations

Last reviewed: 2026-12-31. This page says what DynNav cannot show today. For what it can show, see the
[claim–evidence matrix](../CLAIM_EVIDENCE_MATRIX.md).

## The whole project

| Limitation | What it means |
|---|---|
| No physical robot has run this code | Every robot result is from Gazebo or from offline replay of public recordings. The [validation plan](PHYSICAL_ROBOT_VALIDATION_PLAN.md) has not been executed. |
| No safety certification | Return probabilities hold under the stated hazard model. They are not a guarantee about a building or a robot. |
| Hazard probabilities are given, not learned | The planners assume that each closure probability is known. Calibration to a real site is open work. |
| History is rarely needed | In 73 of 4,000 simulated buildings and in none of 1,000 map tasks does carrying activation history change the best plan. The [earlier paper](../paper/dynnav_r/README.md) used a baseline that did not know the triggers. |
| Closures are independent and triggers known | The propositions of the [current paper](../paper/hazard_interaction/README.md) need both. |
| The door planner was driven in one building of our own | It works through the full Nav2 stack in Gazebo; other buildings and real doors are untested. See [DOORS.md](DOORS.md). |

## The studies

| Limitation | What it means |
|---|---|
| Simulated worlds of one author | The [replicated study](../results/replicated_c01_c26/RESULTS.md) uses separate development and final seeds, but the scenario generators are ours. Nobody outside the project has repeated it. |
| Three hypotheses not shown | C04, C22 and C24 failed in the replicated study. The [follow-up](../results/followup_c04_c22_c24/RESULTS.md) tested new methods for them, so it does not reverse the first result. |
| Two effects too small to matter | The C04 follow-up and the [C11 follow-up](../research_experiments/followup/README.md#c11-room-check) are below the useful size that was fixed before the run. In C11, fewer wrong rooms are accepted at the cost of more good ones rejected. |
| Small learned models | C12, C13, C16, C21, C22, C23 and C24 are small CPU models. They show a mechanism; they do not compete with published large models. |
| C11 and C19 use no large model in the studies | The studies measure the verification layer around a model, not the quality of any vendor's model. |
| The [deep-dive PDFs](../pdfs/README.md) contain numbers that no experiment here produced | They are teaching texts. Do not cite their result tables. |

## ROS 2 and Gazebo

| Limitation | What it means |
|---|---|
| One fixed scene per robot | Each robot repeated its own mission ten times, [270 of 270 finished](../results/mission_repeats/RESULTS.md). This shows that the system runs reliably, not that a method works in other places. |
| In the ROS 2 missions many robots only watch | There, 19 contributions work on live sensor data without driving. These robots do drive with their own algorithm in [separate Gazebo scenes](../results/closed_loop/RESULTS.md), without ROS, and most of them get their position from the simulator. |
| Most contributions are not better than a simple method | The first Gazebo series used plain alternatives that ignore the problem. Against [stronger simple methods](../results/closed_loop_strong/README.md), only C19 of twelve finishes its job more often. In the same test a simple method [beat C12 and equalled C23](../results/closed_loop_second/README.md). Harder jobs may separate them, but none has been shown. |
| No stable effect of history-aware planning in Gazebo | Integration works, but the difference in trigger exposure between planners was not stable across reruns. |
| Start-up can stall | Nav2 or SLAM sometimes does not become ready on a shared CI machine. The harness relaunches only before any motion and records it. |
| Tight timing gates | A run is rejected when executed-pose samples are too far apart. On a loaded machine this rejects some runs that would otherwise count. |
| Smac2D can miss a blocker | In one dynamic scenario Smac2D's costmap did not always show the blocker in time. The trial is then invalid; it is not counted for either planner. |
| Recordings made before 2026-12-31 | They used wheels whose odometry under-reported turns by about 12%. Do not pool them with new runs. See [`results/robot_odometry`](../results/robot_odometry/README.md). |

## Software

| Limitation | What it means |
|---|---|
| The type checker covers only the planners and the provenance code | The rest of the package, the dashboard and the older studies are linted and tested, but not type-checked. |
| Exact planners slow down with many hazards | The time for the chance to return doubles with each active hazard. The [approximate planner](PLANNERS.md) is the fast alternative. |
| CPU only | No CUDA path is tested. |
| Some older scripts need data that is not in the repository | They start and say what is missing. See [LEGACY_SCRIPTS.md](LEGACY_SCRIPTS.md). |
| The researcher API has no login | See [RESEARCHER_DEPLOYMENT.md](RESEARCHER_DEPLOYMENT.md) before you expose it. |
