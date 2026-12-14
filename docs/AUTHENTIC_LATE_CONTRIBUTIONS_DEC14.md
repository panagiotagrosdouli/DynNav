# Late contribution authentic dataset programme

C20/C21/C22: actual Dingo recorded command/odometry input with original SHA-256 verified before training. C20 discrepancy audit does not infer a failure cause from unlabeled telemetry. C21/C22 are matched-budget offline supervised command-prediction diagnostics, not on-policy PPO or a deployed navigation policy. Keep existing synthetic-environment PPO training separately. PAAD (https://github.com/tianchenji/PAAD) is a candidate for independent real failure labels; it is not acquired by this workflow.

No new physical trials. Actual completion requires successful CI and retained reports/checkpoints.

C20 also has executed, separate UCI Robot Execution Failures evidence: 463 physical manipulation episodes, 6,945 force/torque time samples, 3 stratified episode folds per task. The explanations are classifier feature distances, not verified causes or navigation failures. [Report](../evidence/c20_uci_recorded_failure_2026-12-14.json).

C23/C24: TUM RGB-D freiburg1_xyz source archive; original Gaussian geometry integration with independent held-out frame geometry comparison, and actual small depth-supervised volumetric field training with held-out RGB/depth measurements. Not full production Gaussian splatting or physical robot deployment. [Workflow](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/c23-c24-real-rgbd.yml).

C08/C25: published NAVBOT25 physical TurtleBot3 flow labels, offline defensive anomaly detection only, verified publisher checksum on acquisition. The merged CSV does not certify independent capture boundaries. No packet replay, generated traffic or mitigation claim. [Workflow](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/c25-real-navbot.yml).
