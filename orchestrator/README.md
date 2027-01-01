# DynNav Ultimate execution control plane (v0.1, candidate)

Owner: Panagiota Grosdouli. Coordination: Agent 12; security review Agent 07; Studio integration Agent 05 (issue #547). This is separate from `dynnav/researcher/orchestrator.py`, which orchestrates scientific experiments, not AI sessions. No existing ChatGPT automations, CI gates, experiment results or agent branches are modified.

## What runs

Python standard library + local SQLite rollback journal, no third-party runtime dependency. `config.py` registers all twelve existing role branches, acceptance criteria, trusted role prompts and zero default per-agent expenditure caps. `queue.py` provides transactional priority/dependency scheduling, single-agent and declared-resource mutual exclusion, global worker limit, expiring leases, fenced completion, idempotent task IDs, retry history, pause/stop, and conservative rolling 24-hour/31-day reservation budgets. `worker.py` supervises distinct spawned processes and per-attempt workspaces. `github.py` implements repository-only discovery, exact-head diff/check/review inspection, an optional strict merge gate, and read-only Actions congestion observations. `dashboard.py` serves an authenticated local data/control API and standalone dashboard. `__main__.py` supplies the operator CLI and continuous polling loop.

All durable state is in a single local database and attempt directories; use one database and one consistent resource policy on a single host. Do not mount SQLite on NFS or coordinate multiple independent databases. A lease is a fencing mechanism, not a guarantee of exactly-once computation after a process crash. Idempotent read-only work may be retried; expired Codex work fails and pauses its role, retaining candidate artifacts for manual reconciliation. A declared resource key must represent the full overlapping subsystem; the runtime cannot infer cross-chat or cross-branch conflicts. Tasks are submitted by trusted operators; untrusted GitHub issue text is not converted into executable commands. Idle workers sleep, rather than invent tasks. No automatic external write follows a local task completion.

## Start a bounded local run (Python 3.10+ and Git)

Run from the repository root. Keep state outside the checkout, in an owner-only directory on a local disk. The following archive task is a real example using an original evidence artifact, which the operator must obtain independently. The SHA is the frozen primary archive digest, not a fabricated checksum.

```sh
export DYNNAV_HOME="$HOME/.local/share/dynnav-ultimate"
mkdir -p "$DYNNAV_HOME/state" "$DYNNAV_HOME/work" "$DYNNAV_HOME/inputs"
chmod 700 "$DYNNAV_HOME" "$DYNNAV_HOME/state" "$DYNNAV_HOME/work" "$DYNNAV_HOME/inputs"
python -m unittest discover -s tests -p test_ultimate_orchestrator.py -v
python -m orchestrator roles
cat > "$DYNNAV_HOME/inputs/primary-task.json" <<'JSON'
{"id":"primary-archive-inventory-v1","agent":"08","kind":"archive","payload":{"path":"dynnav-primary-retained.zip","sha256":"0c9c9cf46f4fd81034f6e91381cd298b1ff0071d5658c50cada4a22afc624958"},"resource":"primary-archive","priority":10,"attempts":1,"timeout":60}
JSON
python -m orchestrator --db "$DYNNAV_HOME/state/orchestrator.sqlite3" submit "$DYNNAV_HOME/inputs/primary-task.json"
python -m orchestrator --db "$DYNNAV_HOME/state/orchestrator.sqlite3" run --root "$DYNNAV_HOME/inputs" --workspace "$DYNNAV_HOME/work" --once
python -m orchestrator --db "$DYNNAV_HOME/state/orchestrator.sqlite3" status
```

Remove `--once` to process newly submitted tasks continuously while the host and process remain active. `--once` drains only immediately eligible work; it does not wait for a future retry backoff. Submit further trusted JSON task files with distinct IDs and `deps` containing already submitted parent IDs. `git_audit` accepts `payload={"path":"approved-local-checkout","sha":"<full commit SHA>"}`. `archive` verifies original ZIP digest and hashes each member without extraction. Local jobs do not send data externally.

Optional consistent global flags before the subcommand: `--workers 2`, `--daily-cents 0`, `--monthly-cents 0`, `--agent-budgets /operator-owned/policy.json` (mapping role IDs to integer cents). Policy is pinned in the database; a conflicting process is refused. Reservations are charged conservatively per attempt and are not actual invoices. Paid provider execution is not implemented/enabled; nonzero limits do not authorize billing. The default has two workers and zero external spend.

## Agent 11 simulation evidence adapter (candidate)

The `simulation_audit` task kind accepts only an operator-approved, complete Agent 11 manifest as `payload`, role `11`, zero `cost_cents`, a queue `id` equal to `payload.task_id`, and `resource` equal to `simulation-archive:` followed by the manifest's archive SHA-256. It uses the fixed read-only worker in `tools/agent11_orchestrator_worker.py` through the same supervised, fenced child-process execution path as local audits. Python 3.11+ is required for this handler. Provide the original ZIP in trusted immutable/read-only input storage; the operator remains responsible for authentic artifact identity. No external fetch, model call, arbitrary command or extraction. A completed queue task means the audit completed; `reported_mission_passed:false` remains a failed archived mission. Scientific and physical validation remain `not_assessed`. A new regression exercises twelve simultaneous role leases followed by twelve actual local audit jobs on synthetic inputs, not twelve AI sessions. The candidate must pass its new CI and independent security/Studio review before selection or activation.

## Dashboard and Studio contract

In a separate local terminal, set a randomly generated operator token without printing or committing it (for example `export DYNNAV_OPERATOR_TOKEN=$(python -c 'import secrets; print(secrets.token_urlsafe(32))')`). Start:

```sh
python -m orchestrator --db "$DYNNAV_HOME/state/orchestrator.sqlite3" dashboard
```

Open <http://127.0.0.1:8765> and enter the token. All data and administrative API endpoints require the bearer token; the static UI shell contains no records or secrets. API: `GET /api/status`; `POST /api/control` with JSON `{"action":"pause","target":"08"}` or `start`, `resume`, `priority` (queued task ID and integer `value`), `retry` (failed idempotent task), `stop`, `resume_all`. `start`/`resume` make a role eligible for queued work; they do not invent a running process. Status includes observed leases, branch registration, heartbeat, results, recent events, reservation policy, last observed PR/CI records and recorded GitHub request attempts. Provider costs are null if not measured. PR records are last observations; compare with the latest open-PR set. Worker wall time is measured; CPU/GPU utilization and provider invoices are not collected. Do not expose this service publicly or put its token into browser bundles, logs, URLs or git. Agent 05 must integrate via a separately authenticated server-side proxy, never by exposing administrative APIs to the public Research Studio. This PR does not edit Studio.

### Private Studio monitor contract

Optional separate `DYNNAV_MONITOR_TOKEN` (at least 32 random ASCII characters, not the operator token) enables only `GET /api/monitor-status`. The read token cannot access raw `/api/status` or `POST /api/control`; workers must not receive it. The versioned `dynnav-monitor-v1` projection contains observed role/branch registration, queue state, heartbeat, task identity, separate quarantine records, recent event labels and nullable archived mission status. Raw receipt bodies, resources, quarantine reasons, event details and reservation sums are omitted. Cost is unknown, not zero. Failed/blocked/queued/running tasks cannot publish archived mission outcomes; a completed audit may still report a failed mission. This is a new contract, not the legacy Agent 05 #553 `/status` schema; Agent 05 must adapt its private proxy and display separate quarantines/blocked states and timestamps before integration. No public exposure, deployment, or live worker activation is authorized.

## GitHub controller (separate process)

Use a repository-scoped read-only token in `DYNNAV_GITHUB_READ_TOKEN` for `github-discover` or `github-monitor`. Do not give workers this token, merge tokens, API keys or operator tokens. Example after the operator has provisioned access:

```sh
python -m orchestrator --db "$DYNNAV_HOME/state/orchestrator.sqlite3" github-discover
python -m orchestrator --db "$DYNNAV_HOME/state/orchestrator.sqlite3" github-monitor --receipts "$DYNNAV_HOME/reviews" --required 'Python 3.12' --once
```

The check name above is illustrative, not the verified complete protection policy. Configure all actual server-required names. The monitor polls all open PR metadata, samples 50 Actions runs, records exact-head checks for registered role branches, identifies possible obsolete PR runs only when their explicit source head is known, and never cancels runs. Default 300-second polling, minimum 60 seconds; one request every 0.5 seconds at most, bounded pagination, rate-limit backoff and a POSIX singleton controller lock per database. No new Actions schedule. Existing CI has PR concurrency cancellation and pip caching; further trigger/dedup changes belong to Agents 07/12 after inspecting required checks.

`github-review NUMBER receipt.json --required ...` performs a dry-run merge evaluation. A trusted independent reviewer receipt must contain `number`, `head`, `base`, `diff_sha256`, `approved:true`, `reviewer`. Obtain the canonical digest and patch using `python -m orchestrator github-inspect NUMBER` (with the same DB flags) in a trusted process; actually review the complete patch before generating a receipt. The gate rejects incomplete/binary patches, unregistered branches, drafts, conflicts, moving refs, stale approvals, pending/ambiguous checks, unknown protections, missing required server contexts or wrong check app identities. It requires strict server checks, at least one required approval, stale-review dismissal, enforcement for admins, and an explicitly present review-bypass policy with empty users, teams and apps lists. Missing, malformed or unfamiliar allowance metadata blocks even an otherwise eligible merge. Unknown protection or ruleset-only configurations fail closed pending explicit implementation/review. No approval is generated automatically. The live merge flag is deliberately separate: `--authorize-merge` plus `DYNNAV_NON_BYPASS_MERGE_IDENTITY=confirmed` and repository-scoped `DYNNAV_MERGE_TOKEN`. This is an operator attestation, not verification of token bypass privileges. Do not enable until an independent security review confirms a non-bypass identity and branch policy. The controller re-reads the complete branch protection document and rejects any observed change or unavailable policy, checks the exact base and emergency stop immediately before the exact-head merge call, and verifies returned merge SHA/current main. The separate API reads cannot atomically lock policy or base; server-side non-bypass enforcement remains mandatory, and an already submitted remote request cannot be revoked. It never force-pushes, approves its own changes, bypasses rules, auto-resolves conflicts or merges unreviewed output. If GitHub requires merge queues, use a separately reviewed adapter, not this REST merge method.

Current observed main is unprotected; **live merging is blocked**. No branch protection was changed. Do not use manual flags to evade this.

## Optional Codex execution (NOT activated or live-tested)

Install Codex CLI on a dedicated, externally isolated worker host and authenticate a dedicated `CODEX_HOME`. Confirm the account's included-only allowance with no incremental spend, no other project credentials, sandbox support, restricted network and OS resource limits. The worker deliberately refuses paid API keys and cannot independently verify a provider hard cap. Do not activate if those conditions are not independently established. Only then may an authorized operator set `DYNNAV_CODEX_EXECUTION=approved-included-only`, `DYNNAV_CODEX_BUDGET_ATTESTATION=verified-zero-incremental-spend`, `DYNNAV_CODEX_ISOLATION=verified-dedicated-host` and `DYNNAV_CODEX_HOME` pointing to the dedicated authenticated directory. These flags attest prerequisites; they do not create them. The default local Docker service has no network and no Codex CLI; it cannot run this backend.

A trusted `codex` task uses `payload` fields `path` (approved local DynNav checkout), `sha` (full pinned commit), `instruction` (authorized task), and `paths` (allowed write prefixes), with zero `cost_cents`. Worker creates an independent local clone, removes origin, checks out the pinned SHA and registered role branch, invokes `codex exec --sandbox workspace-write --ask-for-approval never --ignore-user-config --ephemeral --json`, preserves restricted JSONL/stderr, checks control metadata and changed paths, and retains a candidate patch/digest. No remote push or live merge credential is provided. Codex output and a completed turn are not independent proof of tests or scientific correctness; Agent 07/appropriate owner must verify candidate in a separate sandbox before a human/authorized integration process commits and pushes. The local adapter fixture used a fake executable to test wiring, not a real AI call. Autonomous PR creation from AI candidates, independent AI review, cross-host scheduling and physical actuation are not implemented. No live AI session has been started by this infrastructure.

## Deployment options

- Local Linux/WSL/macOS host: standard-library process plus supervisor; no extra provider fees for local audit jobs, electricity/host costs remain. Closing ChatGPT does not affect a process on your own host, but shutdown/sleep stops work. Use a single local disk; on process restart the queue recovers leases. Linux is the tested process environment.
- Docker host: prepared `compose.yaml` with restart policy, no network, read-only filesystem, 2 CPUs, 1 GiB RAM and 128 process limit; separate persistent state/work bind mounts. Docker was unavailable during this session, so image build and container restart remain unverified. On a non-root Linux host set `DYNNAV_WORKER_UID=$(id -u)` and absolute `DYNNAV_STATE_DIR`, `DYNNAV_WORK_DIR`, `DYNNAV_INPUT_DIR` to owner-only directories, then `docker compose -f orchestrator/compose.yaml up -d --build`. Submit tasks using the same host state DB and run the local dashboard against it. Docker daemon/host must remain running. Review and pin base image digest before production.
- Authorized cloud/dedicated worker: same local-host design on an existing authorized machine; requires verified always-on access, resource and isolation review, backups and (if needed) authenticated TLS proxy. No server, purchase, paid API, cloud deployment or service has been provisioned. Do not assume a free tier guarantees uninterrupted runtime.
- GitHub Actions: retained for existing verification only, not primary runtime due observed queue congestion. ChatGPT automation quota is independent and untouched.

Back up SQLite using the SQLite backup API or with all processes stopped; do not copy a live DB blindly. Keep state and logs private. Stop all workers via `control stop`; `resume_all` enables new claims but does not restore an already cancelled lease. SIGTERM/SIGINT stops local supervised workers; an orphaned external executor requires independent containment before resuming a role. No indefinite running is claimed from a temporary ChatGPT environment.

## Official technical references (checked 2026-12-16)

- Codex non-interactive mode: <https://developers.openai.com/codex/noninteractive>
- Codex repair loops and sandbox flags: <https://developers.openai.com/cookbook/examples/codex/build_iterative_repair_loops_with_codex>
- SQLite transactions: <https://sqlite.org/lang_transaction.html> ; same-host WAL constraints: <https://sqlite.org/wal.html> (this implementation uses the default rollback journal, not WAL).
- GitHub REST pull request merge: <https://docs.github.com/en/rest/pulls/pulls> ; protection: <https://docs.github.com/en/rest/branches/branch-protection> ; Actions concurrency: <https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-workflow-concurrency>
- Docker Compose service settings: <https://docs.docker.com/reference/compose-file/services/> ; resource specification: <https://docs.docker.com/reference/compose-file/deploy/>
- OpenAI API spend/rate limits: <https://developers.openai.com/api/docs/guides/spend-limits> ; <https://developers.openai.com/api/docs/guides/rate-limits> (API backend not enabled).

---

## Navigation

- [DynNav project root](../README.md)
