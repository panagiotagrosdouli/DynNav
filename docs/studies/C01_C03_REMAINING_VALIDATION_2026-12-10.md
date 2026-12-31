# C01–C03 remaining validation gates (2026-12-10)

Base main: be48157afdfa4632ecbf980e2c0788b7a4de4fd2.

## Newly executed
- C01: secondary paired analysis of 96 archived real-map native PyTorch planning queries, 12 goal clusters per fold, 5,000 cluster bootstrap draws per fold. Manhattan and learned tie-break preserve 96/96 optimum costs; learned tie-break was slower in every archived query. Intervals describe these maps, not a population of sites. No new native timing.
- C02: recovered local 400-window PyTorch pilot report and verified five checkpoint SHA-256 values locally. External frozen MLP inference on Dataset4 and Dataset9 mirror files attributed to Robot3, 3,347 new evaluation windows; strong external undercoverage on Dataset9. Exploratory within-session chronological recalibration improved but did not meet 95% there. These are command-velocity radial-displacement error bounds, not calibrated SLAM pose covariance. The external experiment is JavaScript MLP, not native PyTorch.
- C03: branch-and-bound on two real LiDAR prior-half maps, all 80 archived query attempts (75 reachable), 100,000 DFS-state cap per reachable query. Six global simple-path optimum certificates for L+10*empirical CVaR90 of spatial scores; 69 budget-exhausted. Not a stochastic collision-loss CVaR, not physical navigation. Coarse JavaScript timings included, not hardware deployment latency.
- Dedicated numerical replay workflow added; not yet verified.

## Outstanding gates before claiming full validation
1. C01: independent Python raw-source reconstruction, native optimized cached/lazy inference timing, original archive transformation and rights, physical deployment and full CI.
2. C02: full native PyTorch 1/3 s training, original five-feature model on authentic observations including inliers and entropy; independent external neural calibration across multiple robots/sessions, official archive identity and rights; distinguish control commands from measured velocities, initial oracle pose from live SLAM, scalar error from covariance.
3. C03: scalable exact solver or defensible optimality bounds on 69 incomplete queries, adaptive risk aversion with frozen protocol, independent hazard/occupancy labels, dynamic obstacles, cross-site generalization, appropriate uncertainty-aware risk model and ROS2/Nav2/physical tests.
4. Integration: MR.CLAM and Intel/MIT LiDAR are not synchronized recordings; do not treat unrelated C02 drift radii as calibrated uncertainty for C03 cells. Use a shared, time-aligned recording with pose reference, odometry and LiDAR, coordinate frames and sensor timing verified. Evaluate C01/C02/C03 ablations on held-out trajectories and compare against fixed baselines. Do not equate spatial CVaR with collision probability.
5. CI: latest main runs 48605507715, 48605507777 and 48605507764 all failed. Python job log retrieval returned 404 BlobNotFound. No branch protection or test bypass, no fabricated diagnostics.

All main evaluation observations are real recorded data; generated graph queries and BFS labels are distinguished from physically driven trajectories. No raw-data redistribution or new physical trials. Do not declare C01–C03 scientifically complete.
