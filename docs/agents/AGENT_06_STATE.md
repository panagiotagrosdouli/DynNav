# Agent 06 — execution state (2026-12-16)

Pinned main: d30311f9627a68a01fcbfdcab26ecbe8fc26f185. Branch: ultimate/agent-06-real-data-experiments. No merge requested.

## Completed
- Read pinned gate and dataset programme registries, gap programme, V3 protocol, claim matrix and paper evidence manifest. All 28 gate rows present; 22 distinct retained reports fetched and parsed. Git blob IDs and full registry rows retained in [audit](../../evidence/agent06/c00_c27_registry_audit_2026-12-16.json). This is a report-presence and scope audit, not a source-level rerun or verification of every workflow. All 28 full-real-world gates remain false; zero physical DynNav trials recorded.
- Frozen exploratory protocol: 24d12a160c46812798b5b2c15b970deafba127ac. Statistical script commit c1066f1b376cd3a18ce5bcf8a681bd75c7787241. Actual result commit b738a3349f51d96ebfd3569f9c30f651e91c6a08. Audit commit d12528cde65f31aef09eb38190de0e79405b2b57.
- C19 783 queries in 11 buildings; paired macro effects TF-IDF minus raw TF: recall@1 +0.0280159 (95% bootstrap [-0.0252844,0.0777492], Holm p=.345703125), recall@5 +0.0637914 (95% [0.0206432,0.1122721], Holm p=.05859375), MRR +0.0467307 (95% [0.0139635,0.0794486], Holm p=.05859375). No Holm-adjusted significance at .05. Intervals marginal, exploratory, sign-exchangeability assumption and small cluster count. No new independent heldout data, visual or LLM result.
- Eight actual known-answer/validation tests passed in Code Mode JavaScript runtime. CLI wrapper itself not executed in this session. Reproduce in a checked-out branch with Node 22: `node scripts/agent06/r2r_cluster_reanalysis.mjs evidence/dataset_program_c19_c26_c27_2026-12-14.json /tmp/agent06-r2r.json`. CLI also hashes exact source bytes with SHA-256. Executed result identifies source Git blob 5dc9b44b59ad88d9dbe278138c48b4a803dae6af; raw SHA-256 not computed in the executing runtime. No invented results.
- C27 source report: 1/193 training and 0/109 test positive revisits. Positive-class validation impossible on this holdout; no physical irreversibility inference.

## Acquisition and execution blockers
- Local `git clone --filter=blob:none --single-branch --branch main https://github.com/panagiotagrosdouli/DynNav.git repo` failed DNS resolution. Local clone log SHA-256: 70beddbc537f195d254bac521d4da5baf86d0137ae4673534877105c782621bf.
- `curl -I --connect-timeout 5 --max-time 8 https://asrl.utias.utoronto.ca/datasets/mrclam/` and `curl -I --connect-timeout 5 --max-time 8 https://bringmeaspoon.org/` both exit 6 (DNS). Local probe log SHA-256: f505d47630d9feb098cff8127f6769fb04d7a27335baef87de8c6d55f1418048. Python 3.13.5, Node 22.16.0, 5 logical CPUs reported; GPU unverified. No new raw bytes downloaded or original archive hashes calculated. BLOCKED_EXTERNAL.
- Original R2R publisher: https://bringmeaspoon.org/ ; Anderson et al. CVPR 2018. Matterport3D terms apply to derived data; MIT code license does not authorize dataset redistribution. MR.CLAM publisher: https://asrl.utias.utoronto.ca/datasets/mrclam/ ; DOI 10.1177/0278364911398404. Original archive identity and redistribution license not established; no raw data redistributed. Other candidate datasets not yet audited independently.
- Hardware, synchronized physical data and operator approval unavailable. CI dispatch unavailable through connected GitHub actions; no new workflow submitted or claim of completion. No changes to shared CI or other agents' implementation. No direct inter-agent coordination established.

## Next execution queue
1. Restore authorized network-enabled checkout; run CLI and confirm source bytes and report hash; inspect relevant workflow state; review original licenses and acquisition budget.
2. C11 paired imagery/instructions, C27 session-level positive support with frozen criteria; do not alter thresholds post hoc. Verify pending workflows before rerunning.
3. C00/C04/C06/C18/C27 matched physical collection with Agent 09 and approvals; synchronized power/RSSI, measured return outcomes, calibration and independent review.
4. Independent session/site checks and matched baselines for remaining tracks as recorded in audit. Coordinate with Agents 01/02/07/08/09/11/12 before modifying shared code/CI. No full-real-world gate promoted.
