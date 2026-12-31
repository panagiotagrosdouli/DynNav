# Late contribution authentic dataset programme

C20/C21/C22: actual Dingo recorded command/odometry input with original SHA-256 verified before training. C20 discrepancy audit does not infer a failure cause from unlabeled telemetry. C21/C22 are matched-budget offline supervised command-prediction diagnostics, not on-policy PPO or a deployed navigation policy. Keep existing synthetic-environment PPO training separately. PAAD (https://github.com/tianchenji/PAAD) is a candidate for independent real failure labels; it is not acquired by this workflow.

No new physical trials. Actual completion requires successful CI and retained reports/checkpoints.

C20 also has executed, separate UCI Robot Execution Failures evidence: 463 physical manipulation episodes, 6,945 force/torque time samples, 3 stratified episode folds per task. The explanations are classifier feature distances, not verified causes or navigation failures. [Report](../../evidence/c20_uci_recorded_failure_2026-12-14.json).

C23/C24: TUM RGB-D freiburg1_xyz source archive; original Gaussian geometry integration with independent held-out frame geometry comparison, and actual small depth-supervised volumetric field training with held-out RGB/depth measurements. Not full production Gaussian splatting or physical robot deployment. [Workflow](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/c23-c24-real-rgbd.yml).

C08/C25: published NAVBOT25 physical TurtleBot3 flow labels, offline defensive anomaly detection only, verified publisher checksum on acquisition. The merged CSV does not certify independent capture boundaries. No packet replay, generated traffic or mitigation claim. [Workflow](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/c25-real-navbot.yml).

## Observed results (successful runs)

- [Dingo C20–C22](../../evidence/c20_c22_real_dingo_training_2026-12-14.json): 2,305 aligned steps; 1,490/338/453 train/validation/test histories; eight held-out unlabeled discrepancies in 461 test steps. Three seeds and two schedules, 480 actual gradient updates each. Mean uniform/curriculum linear RMSE 0.01924/0.01990 m/s; command persistence 0.00344 m/s. Curriculum did not beat uniform; both learned models lost to persistence. Not PPO.
- [TUM C23–C24](../../evidence/c23_c24_real_tum_training_2026-12-14.json): downloaded 448204271 bytes, SHA-256 a0236d97b8c30cd93b653656d2b6c293ff7c982a4130ef2a1a8beecdb124ef98; 32 train and 12 held-out frames. C23 native Gaussian map 1163 centers vs 1920 sampled points, nearest-neighbor RMSE 0.06144 vs 0.06042 m. C24 actual 2-seed volumetric field training, held-out PSNR 14.37 / 14.07 dB, depth RMSE 0.221 / 0.242 m; weak descriptive dropout/error correlation, no calibration guarantee.

These are one-recording/one-scene diagnostics, with negative results retained. Full checkpoints and raw-derived reports are in the linked Actions artifacts; third-party raw datasets are not committed.

- [C08/C25 NAVBOT25 observed result](../../evidence/c08_c25_real_navbot25_2026-12-14.json): original published CSV 100616844 bytes, published MD5 verified, computed SHA-256 f0f694939068f21a3d1e3c0320d8ecc658e66dc8f169f4a1d6ec90fa88d4de2f. 192,213 valid flow records; 15755 held-out normal flows. Both tested defensive scores produce identical aggregate confusion matrices, recall 48.79%, FPR 10.21%, precision 97.51%. No multivariate benefit established. The observed file count differs from the paper's stated 188,213; no rows removed to force agreement. File-order normal partition is not an independently documented capture split, and labels indicate scenarios rather than verified per-event truth. No live traffic or physical mitigation tested.
