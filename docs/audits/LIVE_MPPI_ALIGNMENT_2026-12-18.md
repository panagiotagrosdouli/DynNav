# Live MPPI alignment commissioning — 2026-12-18

Baseline [run 50390243290](https://github.com/panagiotagrosdouli/DynNav/actions/runs/50390243290), C03 job 155466005165: active MPPI DiffDrive, PathAlignCritic and PathAngleCritic thresholds 0.5 m, terminal error 0.12194873653316024 m, status 6, error 105.

Intervention [run 50391058266](https://github.com/panagiotagrosdouli/DynNav/actions/runs/50391058266), C03 job 155468852474: active readback confirms both thresholds 0.15 m, terminal error 0.11984118276607161 m, status 6, error 105.

Both failed the unchanged acceptance gate. The difference of approximately 2.1 mm is descriptive, not a causal or statistically established improvement. Other intervention jobs were unfinished at review. No physical robot trials or independently downloaded raw archives were evaluated. Do not promote this setting as a validated fix. Preserve both runs and investigate controller terminal behavior before further tuning.
