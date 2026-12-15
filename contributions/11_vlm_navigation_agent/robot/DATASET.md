# C11 Iris: real dataset and calibration

[Publisher source](https://bringmeaspoon.org/) · [Observed scoped run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49477155172) · [Exact executed revision](https://github.com/panagiotagrosdouli/DynNav/commit/40c4e988401ec4b7a24b8358c8c125fdd62d2526) · [Retained report](../../../evidence/c11_r2r_annotation_context_2026-12-10.json)

Dataset: R2R annotations; licensed RGB required. Historical run completed successfully; scope: frozen CLIP real photos, recognition only. The retained report is not necessarily the exact run archive. No physical DynNav trial or full validation is claimed.

[Dataset contract](dataset.json) · [Calibration requirements](calibration.json)

Prospective holdout: building and paired image-instruction. Metrics: grounding accuracy; invalid goal rejection. Remaining gate: R2R text is not VLM input; licensed paired images and visual goal truth required.

Reproduce the observed workflow at its recorded revision and review publisher data terms. Raw third-party data are not stored in Git. Simulation design settings are not measured hardware calibration. Required measurement evidence: measured geometry/wheel track; encoder scale and odometry residuals; IMU bias/noise; sensor extrinsics and clock alignment; measured velocity/acceleration/braking bounds; rgb calibration and uncertainty; depth calibration and uncertainty; RGB-depth registration and metric goal truth.
