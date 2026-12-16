# Operational verification — 2026-12-16

Source repository baseline observed: `581b850a7a9006ddc683310bf9f8fdbe53d5251f`. Infrastructure branch `ultimate/orchestrator-runtime`, coordination issue #548. No modifications to other agent branches, shared workflows, main, deployments or ChatGPT automations. GitHub connector read/write is available. Direct local `git ls-remote` failed DNS (`Could not resolve host: github.com`), so no full checkout or live local GitHub REST test. `codex`, `docker`, `gh`, `ollama` unavailable; no API/GitHub token environment variables present. Python 3.13.5, SQLite 3.46.1, Git 2.47.3 and Linux prlimit available. No persistent host or Docker/systemd activation attempted.

## Executed infrastructure test suite

Command: `python -m unittest discover -s orchestrator/tests -v` on final local source. **20 tests passed, zero skipped**, elapsed 7.043 s. `python -m py_compile orchestrator/*.py` passed. Tests include 20 competing claims over separate SQLite connections (one winner), overlapping scope/agent locking, dependency ordering, unique task identity, persistent heartbeat/expiry/fencing, verified orphan recovery, bounded retry, daily and monthly reserved time, rejection of paid/backend requests, priority/pause, stop latch, authenticated HTTP state and controls, mock GitHub exact-head eligibility/merge/rejection, two concurrent subprocess jobs with real local Git checkout, and emergency-stop termination of a long-running test. The GitHub adapter tests use an in-memory fake; no real merge. Test fixtures are not experiments.

## Bounded actual DynNav regression execution

Created a minimal local Git repository containing exact reconstructed source blobs from prior Agent 03/07 work; this is **not a full DynNav clone or a GitHub revision**. Pinned local fixture commit `9552a16f18dcd30724ad845a4436369ba72d1828`. Source Git blob identities confirmed by `git hash-object`:

| File | Git blob SHA |
|---|---|
| `scripts/live_nav2/verify_mission.py` | `903ed3e1ab1ba88ce9b50e07c4e1f619f0cfbc58` |
| `scripts/live_nav2/test_verify_mission.py` | `3852723972ac93b325720a9e09db64d52ee8ade4` |
| `scripts/agent07/verify_nav2_report.py` | `c5954fef0ae93265787feea418703b24c88d1a6f` |
| `scripts/research_fleet/simulation_guard.py` | `8b3421bbe2fc62e1110672ab3590ccbd8c35d856` |
| `scripts/research_fleet/test_simulation_guard.py` | `aa29245b6899319e760102f2239f5ab3e099f535` |

The first two match PR #513 head `044abdc331be86a4ca70f645e76fdeb8bbd103c6`; independent checker matches Agent 07 source inspected earlier. A local harness unittest calls the unchanged checker with the pinned verifier path. Enqueued two approved read-only verification manifests (agent 03 and 07), then executed `python -m orchestrator.runtime --db e2e/final.db run --source e2e/source --workspaces e2e/final-work --once` and status. Both tasks succeeded, two isolated branches/checkouts, identical pinned fixture SHA; recorded attempt start/end intervals actually overlapped. Final run:

| Task | Actual execution outcome | Wall seconds |
|---|---|---:|
| actual-nav2-regression | 11 unittest methods passed, 0 skipped | 2.922 |
| actual-qa-contract | 1 wrapper unittest passed; original QA contract output 14/14 | 4.215 |

These are actual local executions of existing project verification code, not twelve model-powered agent runs, physical/simulation evidence, fresh scientific experiments or independent-agent reproduction. No paid inference calls, purchases or physical actions. Local host energy cost unknown. No new remote workflow dispatch. Initial live connector observation: 343 queued / 73 running Actions workflows; branch-rule endpoint read unavailable through connector. Keep merge disabled until actual protections and non-bypass credentials are verified.

## Outstanding gates

Independent Agent 07 security review, Agent 12 task/merge policy review, Agent 05 authenticated Research Studio proxy, full network-enabled repository checkout, actual local Codex/model test and resource verification, live PR publication verification, real read/merge test on authorized non-production test candidate, service/container build and host restart verification, disk quota and OS-user isolation. No active 24/7 service, no all-agent model execution, no production deployment or automatic conflict resolution claimed. Existing independent ChatGPT sessions do not share this database; do not activate overlapping write jobs until coordination is verified.

## Follow-up publication and REST contract verification

Added `publish.py` and six regression tests: actual local Git candidate tree creation with mocked REST blob/tree/ref/PR operations, idempotent retry, out-of-scope rejection before remote writes, stale receipt/base rejection, wrong tree rejection without ref creation, read-only task rejection, and allowed compare endpoint versus path traversal. A review discovered that the earlier REST path guard rejected legitimate `BASE...HEAD` comparisons; corrected it to reject actual traversal segments instead. The final expanded `python -m unittest discover -s orchestrator/tests -v` run reported **26 passed, zero skipped**, elapsed 6.494 s. Publisher disabled by default; no live REST publication or merge performed by the package. Actual GitHub connector publication of this infrastructure candidate is separate from tests of its own REST adapter. All final changed files must match local-tested Git blob hashes. See draft PR #556 and issue #548.
