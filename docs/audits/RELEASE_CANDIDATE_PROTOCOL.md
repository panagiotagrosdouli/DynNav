# Release candidate protocol — exact revision software gates

Do not release from a moving main branch merely because earlier PRs merged.
The selected 15 workflow gates are enumerated in
[scripts/check_release_candidate.py](../../scripts/check_release_candidate.py).
They cover canonical CI, paper compilation, dependency audit, web and
dashboard builds, browser API, native SLAM, C00/C02/C20–C27 recorded contracts,
dataset programme, shared live missions, dedicated full fleet including both
C22 arms, and the C27 reference mission.

After reviewing and merging the gate itself, select a fixed candidate commit.
Use a reviewed candidate branch or tag pointing to that commit, and dispatch
each required workflow at that ref with its full default evaluation scope.
For dedicated robot Nav2, select all C01–C26, research_scene=false and
retain both C22 arms; for web portal, keep deploy_pages=false.
Do not start a public deployment as part of this verification.
After all runs finish, dispatch [Release candidate validation](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/release-candidate-validation.yml)
at the identical ref and enter its full 40-character SHA.

The gate reads Actions API receipts with read-only permissions. It rejects
missing, incomplete, failed, canceled, duplicate-name or wrong-SHA jobs;
the latest manually dispatched run of each workflow must pass. Across partial
reruns of that run, the latest execution of each job is used, with its attempt
number recorded. Historical duplicate names within an attempt, wrong-SHA jobs,
empty attempts, incomplete pagination and any non-skipped Pages deployment
in any attempt fail closed. Partial fleet matrices cannot pass. A successful receipt establishes the selected CI software gate,
not full raw-data reproducibility, independent scientific replication,
bibliography completeness, physical safety or publication readiness.
The API gate checks run and job metadata, not every produced artifact.
Inspect individual retained artifacts before an actual release; do not
publish a release or create a release tag automatically from this gate.

## Verified C02 transport follow-up

[Run 49752117361](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49752117361)
produced artifact 16978357885, with verified SHA-256 and ZIP CRC.
[The retained aggregate receipt](../../evidence/c02_real_dds_session_verified_2026-12-16.json)
records 217/217 DDS responses, 12 radii per response, and zero discrepancy
from the offline predictions. The fixed-radius nominal 90% coverage is
204/217; raw and globally scaled methods cover 208/217 and the quantile-bin
method 209/217, with different mean radii. These are descriptive
single-held-out-session metrics, not guaranteed coverage or model superiority.
The raw and global scales give the same coverage in this evaluation.
No per-query source data are included in this receipt; no new run is claimed.

## Other release boundaries

The manuscript numeric and bibliography preflights are separate from
publication acceptance. Vercel project creation returned HTTP 403 in the
previous deployment attempt. A physical robot experiment and independently
validated safety remain out of scope of this automated gate.
