# DynNav orchestration runtime

A single-host, persistent, zero-paid-call-by-default orchestration reference implementation. This directory is independent of existing experiment orchestration and CI workflows. It does not activate or replace any existing ChatGPT automation, workflow, service or specialist branch.

## What runs now

- Twelve registered specialist identities (01–12) with role, branch and acceptance criteria. All begin paused. A role is not an active AI session.
- SQLite-backed priorities, immutable dependencies, atomic claims, exclusive agent and canonical scope leases, heartbeats, bounded retries, audit events and reservation accounting. Expired leases enter quarantine; they are not silently reassigned.
- Bounded local subprocess workers for operator-approved replay-safe commands. Each attempt has its own directory. The supplied workspace adapter makes a pinned local Git clone and checks read-only cleanliness. Workers receive a small environment allowlist, not the supervisor's API or GitHub credentials.
- Resource limits for POSIX CPU time, virtual address space, output-file size and wall time; the example service also caps aggregate resources. These are not a security sandbox for hostile code. Workers must be trusted, and external process isolation is required for untrusted/model-generated code.
- Localhost-only authenticated status/control API and a browser dashboard. The page shell is public on localhost, but live status and control endpoints require a bearer token. No credential or lease token is shown by the dashboard.
- Role-specific Codex command planning, without model invocation. A separately authorized, credentialed, sandboxed execution adapter and provider-enforced spend ceiling are prerequisites for autonomous AI work.
- A separate exact-head GitHub inspection and explicitly authorized merge entry point. The supervisor never invokes it. Main branch protection, strict required checks, independent trusted approvals, reviewed diff hash and scientific gates must all be verified. No live merge was attempted.

## Requirements and local setup

Linux/POSIX, Python 3.10+ and Git. No Python packages are needed for the supervisor. Task-specific dependencies must already be installed in the approved environment. Use a private, persistent local filesystem; do not share the database over NFS or run separate hosts against it. Workspaces and logs consume disk; monitor and archive them using a separately approved retention policy.

From the repository root:

```sh
umask 077
mkdir -p "$HOME/.local/state/dynnav" "$HOME/.config/dynnav"
python3 -m unittest discover -s orchestrator/tests -v
cp orchestrator/catalog.example.json "$HOME/.config/dynnav/catalog.json"
# Edit absolute paths and pin a reviewed local Git commit that contains the tests.
DB="$HOME/.local/state/dynnav/queue.sqlite3"
python3 -m orchestrator.runtime --db "$DB" status
python3 -m orchestrator.runtime --db "$DB" enqueue runtime-smoke-001 07 runtime-tests runtime-code
python3 -m orchestrator.runtime --db "$DB" resume 07
python3 -m orchestrator.runtime --db "$DB" start
python3 -m orchestrator.runtime --db "$DB" run --catalog "$HOME/.config/dynnav/catalog.json" --workspace "$HOME/.local/state/dynnav/workspaces" --workers 2 --once
```

Remove `--once` for the continuous scheduler. With no available work it sleeps rather than making paid calls. The task catalog is a trusted operator file; never build it directly from issue text, a model response, or a PR diff. Use canonical scope names approved by Agent 12 for overlapping files/resources. Scope matching is exact, not inferred from paths. Only new tasks can depend on existing task IDs, preventing dependency cycles. Unknown or invalid catalog entries quarantine instead of running. All nonzero reservations are denied by the current worker. The reservation ledger is not a provider billing meter.

Use `pause ID` to prevent new claims by an agent, `resume ID` to permit them, `priority TASK NUMBER` for queued work, `stop` to disable scheduling and interrupt live workers, `retry TASK` for known failed replay-safe work. To clear an uncertain task, first independently verify that no old process or external side effect remains; then use local-only `reconcile-failed TASK` and, if safe, `retry TASK`. A quarantined task holds its agent and scope and counts against worker capacity. Do not clear it just because a lease expired. The single-host supervisor uses an advisory file lock. The service should use a control group to terminate descendants; subprocess limits alone do not confine hostile programs.

## Dashboard

Generate a local random token (never commit it):

```sh
umask 077
printf 'DYNNAV_MONITOR_TOKEN=%s\n' "$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')" > "$HOME/.config/dynnav/monitor.env"
set -a; . "$HOME/.config/dynnav/monitor.env"; set +a
python3 -m orchestrator.monitor --db "$DB"
```

Open `http://127.0.0.1:8765/` on the host and enter the token locally. Remote use requires an authorized secured tunnel or authenticated reverse proxy; do not expose this port to the public internet. The monitor reports actual queue/role state, outcomes and reserved amounts, not simulated activity or model costs. Integration into the existing Research Studio UI is a follow-up for Agent 05; no web deployment has been performed.

## Optional persistent host service (not activated)

Example user services are under `deploy/`. Adapt paths, limits, and host policy, then copy to `~/.config/systemd/user/` and use `systemctl --user daemon-reload`. Start the configured worker and monitor only after review. Enabling boot startup and user lingering requires a conscious host-owner decision. The database starts stopped, so a new service will not begin work until explicitly enabled. After a crash, old leases remain fenced and expire into quarantine. No always-on host, service manager, provider account or cloud instance is provisioned by this branch. Docker/multi-host operation is not validated; a local host is the tested architecture.

## AI and integration boundaries

Generate a role-specific command plan (does not run Codex):

```sh
python3 -m orchestrator.codex_plan 10 <exact-40-hex-commit> 'Reproduce one approved benchmark'
```

The plan uses the documented noninteractive `codex exec --json --sandbox workspace-write` interface. Install and authenticate on a separately authorized host only. Before enabling live model calls, enforce a provider-side expenditure cap and isolation; record model, token use and actual billing, and test the adapter. Do not put keys in a task, repository, dashboard, or transcript. The zero-cost local supervisor deliberately does not inherit API credentials. It does not create tasks from untrusted issues, automatically select research priorities, auto-commit model patches, or silently authorize new spend.

`github_gate.py` defaults to inspection. It requires a repository-scoped read credential in the local environment and a trusted operator policy with `reviewed_head`, `reviewed_diff_sha256`, `required_checks`, `trusted_reviewers`, `min_approvals` and `scientific_gates_verified`. An explicit privileged merge additionally requires `allow_merge: true`, exact `pr_number`, `expected_head`, a separate coordinator credential, `DYNNAV_ENABLE_MERGE=1` and `--execute-merge`. Do not enable until protections and permissions are independently verified. Required live protection information inaccessible or absent means fail closed. Exact head is sent with the merge request and the returned merge commit is checked against main. A write with uncertain result must never be retried automatically. Repository protections, credentials and workflows are not changed here. The observed `main` was unprotected; no live automatic merge is eligible. The Agent 12 registry stays under Agent 12 ownership; this runtime does not replace or synchronize it automatically.

## CI and scientific evidence

No new active Actions workflow and no cancellation of another agent's runs. At inspection: 142 workflow files, 341 queued runs and 66 in progress. Counts are snapshots, not available CI capacity. The coordinator should review path filters, reusable dependencies/caches, superseded-run cancellation within the same branch and experiment-safe concurrency groups before enabling additional CI; protected and scientific checks must remain intact. A full checkout/integration test is required before approving this PR.

`evidence/unit-tests.txt` contains actual local unittest output. `evidence/local-e2e.json` contains the bounded orchestration trial, pinned upstream reference and blob hashes, task outputs and ordering. The trial uses ten hash-verified DynNav files and two deliberately empty import shims in a local fixture commit, not a full checkout, and executes deterministic work packages under roles 10, 07 and 12, not independent LLM sessions. Reproduce using the pinned source files available locally:

```sh
python3 orchestrator/tests/e2e_source_subset.py --source-dir /path/to/verified/source --output /tmp/dynnav-e2e.json
```

Official implementation references: Python `sqlite3` transaction control (https://docs.python.org/3/library/sqlite3.html), Codex noninteractive structured execution (https://developers.openai.com/blog/eval-skills), GitHub protected branches (https://docs.github.com/rest/branches/branch-protection), and exact-head merge API (https://docs.github.com/rest/pulls/pulls). No physical experiments, full-repository CI, live provider calls, live merge, browser automation UI test or unattended 24/7 execution are claimed.
