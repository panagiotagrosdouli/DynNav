# DynNav Ultimate persistent runtime — bounded pilot

Owner: Panagiota Grosdouli. Coordination issue #546. Starting upstream main `581b850a7a9006ddc683310bf9f8fdbe53d5251f`. Separate package; does not replace `dynnav.researcher.ExperimentService` or any ChatGPT scheduled task. Python 3.10+ and Git on Linux; stdlib scheduler. No new Actions workflow or production deployment. Default built-in paid AI budget is zero; no paid AI provider is configured. Local host energy, hardware, and subscription costs are not measured.

## Start a single-host pilot

Run from the repository root, under a dedicated unprivileged user with a private state directory and no GitHub/API credentials. Prefer an externally isolated host/container. A source must be a **trusted local Git clone** of DynNav; tasks are explicit operator-approved JSON, never instructions executed directly from issue text, PRs or model output. Use a clean, pinned source commit and narrow declared resource paths. The scheduler does not fetch/push or change `main`.

```sh
umask 077
python -m unittest -v orchestrator.test_runtime
python -m orchestrator.cli --db orchestrator/state/queue.db init
# Replace source and sha in the example with your own local clone and its full Git SHA.
python -m orchestrator.cli --db orchestrator/state/queue.db enqueue task.json --priority 10
python -m orchestrator.cli --db orchestrator/state/queue.db run --root orchestrator/state/workspaces --once
python -m orchestrator.cli --db orchestrator/state/queue.db status
```

Example `task.json` (placeholder SHA is NOT executable until replaced):

```json
{"id":"core-verification","agent":1,"source":"/absolute/path/DynNav","sha":"REPLACE_WITH_FULL_GIT_COMMIT_SHA","paths":["dynnav","tests/test_recovery_policy_reference.py"],"argv":["python","-m","unittest","discover","-s","tests","-p","test_recovery_policy_reference.py"],"timeout":120,"max_attempts":2}
```

Omit `--once` for a foreground polling scheduler; it starts new eligible tasks when slots become free. `--once` drains currently eligible work, not future retry times. `enqueue --after task-a task-b` adds dependencies (existing tasks only, prevents cycles). Duplicate task IDs are rejected. Terminal failed dependencies remain blocked until an operator creates a new task series; no automatic rewriting of evidence. Twelve role-specific prompts are seeded in `agents` on initialization; task IDs and lease tokens identify distinct attempts. Default budgets: 2 concurrent workers, 7200 seconds of reserved worker time per UTC dispatch day, 72000/month, 3600/day per agent. Limits are persisted; use identical CLI options for all processes. Each attempted task reserves its full timeout (including setup), even if it exits early; no refund on failure. These are conservative dispatch-window worker time budgets, not CPU utilization or provider-dollar limits. Tasks crossing midnight are charged to the dispatch window. Max timeout 3600 seconds, max attempts 3. Actual elapsed seconds and log hashes recorded. Keep the DB on local durable storage, not NFS or a multi-host shared filesystem. Back up via SQLite online backup, not by copying a live database without WAL.

## Leases and recovery

`BEGIN IMMEDIATE` serializes claim/lease/budget updates. Running and quarantined tasks occupy worker slots, one per agent and nonoverlapping canonical path scopes. Lease token fences stale completion; heartbeat renews while subprocess runs. On process loss, an expired lease becomes quarantined; it cannot reassign automatically because a surviving process might still act. Operator must inspect/kill the old process and descendants, then `reconcile TASK --verified-worker-stopped`. A new attempt uses a new isolated checkout and retains prior ledger/logs. Normal command failures retry with bounded exponential delay. `control restart --task TASK` copies a terminal failure into a new task ID and retains the old outcome; dependencies referring to the original failure remain blocked. `control pause --agent 1` stops new claims (not active work); `control resume --agent 1` resumes. `control stop` persists global stop and workers terminate process groups at the next heartbeat/poll. `control resume-all` clears stop; restart supervisor separately. SIGTERM/SIGINT stops local supervisor. This is not a distributed lock across existing ChatGPT agents: Agent 12 must assign nonoverlapping jobs and coordinate with the existing registry/issues before enqueue. A lease is not proof of process death or physical safety.

## Optional local coding model

`enqueue-local-codex SPEC TASK_TEXT VERIFICATION_JSON --model LOCAL_MODEL --confirm-local-only` builds an operator-approved task with the specialist prompt, narrow paths and explicit independent command (JSON argv array). It uses the official noninteractive Codex CLI, local Ollama provider and workspace-write sandbox; no model download, no remote API key, no `danger-full-access`, no automatic push. Requires installed Codex CLI, preinstalled **local** model, independently configured egress restriction (allow only local model service), and host sandbox support. Fresh worker HOME, no inherited API tokens. Do not select cloud models or pay for provider use. Codex exits on missing runtime; a failed task is not a scientific success. Changes to shared workflows/orchestrator and symlinks are rejected; verify command must pass before local commit; head/branch must remain pinned before local commit. The resulting local commit still needs independent review and a separately authorized PR push. This adapter's argument/scope contract was tested, but a real LLM coding run is **not verified** here. Paid OpenAI API integration is intentionally not enabled; a later budgeted provider adapter needs explicit authorization and provider-side controls.

## Dashboard and Research Studio handoff

Start the separate loopback HTTP service:

```sh
# Generate/store a private operator token locally, never in Git.
export DYNNAV_OPERATOR_TOKEN="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
python -m orchestrator.cli --db orchestrator/state/queue.db dashboard
```

Open http://127.0.0.1:8765 and enter the token. Only the HTML shell is public on loopback; status and control require Bearer auth. `GET /status` returns actual SQLite state, role IDs, leases, last result/branch/SHA, attempt ledger, budget reservations and events. `POST /control` accepts `action`, optional `agent`, `task`, `priority`. Actions: pause/resume, priority, restart, stop/resume-all. No remote command submission, tokens or raw logs through dashboard. This is a local development interface, not production auth/TLS or public hosting. Agent 05 should integrate read-only JSON using a server-side authenticated bridge, keep tokens outside frontend bundles, and add independent authorization/CSRF controls before exposing administrative actions. Live PR/CI status, validation gates, actual model token usage and electricity cost are not wired into the dashboard yet; do not infer them from task success.

## Agent 12 GitHub integration

The operator-only GitHub CLI uses a separate `DYNNAV_COORDINATOR_TOKEN`, restricted to this repository. Workers never inherit it. `github-inspect` discovers open PRs; `github-inspect NUMBER` reads exact-head text patches (bounded pagination, rejects incomplete/binary/rename diffs), check runs/statuses and GitHub GraphQL merge/review state. This is review evidence, not an automatic AI code review. Agent 12 independently reviews the actual diff and writes a trusted local receipt `{number, head, base, diff_sha256, approved:true}`; required checks file is a JSON list of `[check_name, trusted_app_id]`. Receipt not generated automatically. `github-merge NUMBER RECEIPT CHECKS --enable-merge` refuses unless exact-head/base receipt, same repository/ultimate branch, main, non-draft, CLEAN/APPROVED, all required checks completed successfully, legacy statuses successful, and strict server branch protection is verified (mandatory fresh reviews, strict required checks, admin enforcement, no review bypass). No admin bypass; exact head SHA sent to GitHub. Refuse missing data and unknown policies. Ruleset-only repos need a separately reviewed equivalent. Post-merge retrieves PR receipt and main SHA; post-merge CI remains explicitly unverified until inspected. Unknown merge outcomes require reconciliation, never blind retries. No actual merge attempted in this session. API adapter tested with controlled responses; live connector read verified #515 draft, 13 patch files, 22 queued and 3 pending workflows; connector branch protection read 403, rulesets returned empty. Do not enable live merges until authority and policy are independently verified. Prefer GitHub App/fine-grained non-bypass credentials: contents/PR read, checks/status read, and only the coordinator's separately scoped merge identity may write contents. If protection metadata needs higher privileges, use independently approved policy inspection; do not grant workers admin access.

## Deployment options

- Local Linux computer: free of added service charges; requires machine powered on, no suspend, sufficient disk/CPU, dedicated user. Optional systemd service with Restart=on-failure, persistent state path, dedicated user, CPU/memory/task limits. No service installed here.
- Docker: example `compose.yaml` uses network-disabled, non-root, read-only filesystem with persistent bind mount and limits. Create `orchestrator/state` owned by UID 10001, set `DYNNAV_SOURCE` to the authorized local clone, task source `/repo`. `docker compose -f orchestrator/compose.yaml up -d --build` only after review. Container build needs image/package downloads. Image includes stdlib and Git, not scientific dependencies or Codex; add pinned reviewed dependencies for chosen tasks. Use `docker compose ... run --rm worker enqueue /state/task.json` to add explicit jobs. Docker not present here; configuration not built or run. Host and Docker daemon must remain active. Keep secrets out of the image and never mount Docker socket.
- Always-on authorized server: same runtime, local durable disk, OS/cgroup restrictions and separately authenticated coordinator/dashboard; no cloud instance or paid resource created. Verify host uptime, backups, process-tree isolation, egress, storage quotas, provider quotas and rate limits. A server may stay on after the owner's laptop closes; this chat's ephemeral container does not.

## Acceptance boundaries and next steps

The runner is for trusted code: process groups, private HOME and path checking are not a hostile-code OS sandbox. Escaping descendants, hidden ignored files, malicious source/test commands and OS compromise require container/VM/cgroup isolation; disk quotas and hard network egress controls must be configured externally. Do not run external PR code with credentials. Budget limits cover declared walltime reservations, not monetary spending by arbitrary trusted commands. Existing scheduled agents are outside this scheduler, so do not duplicate their tasks. No automatic task discovery from untrusted issues, no automatic PR push, no self-merge or background activity claimed. Full repository clone failed DNS in this environment. No Codex, Ollama or Docker binary/credentials were available. Verify production host, actual local model execution, independent QA, authenticated integration with Research Studio and real post-merge CI before declaring full 24/7 operation.

CI audit: 142 workflow files; last 30 observed runs 27 queued and 3 pending. Existing CI uses PR concurrency cancellation and pip caching; paper build already has path filters. Agent 10/12 should audit required checks and deduplicate only demonstrably obsolete runs, preserve required-check semantics and prior evidence. No cancellation, path-trigger change, workflow addition or dispatch performed by this branch.

Official references (checked 2026-12-16): [Codex noninteractive mode](https://developers.openai.com/codex/noninteractive), [CLI options](https://developers.openai.com/codex/cli/reference), [authentication](https://developers.openai.com/codex/auth), [Python SQLite transactions](https://docs.python.org/3/library/sqlite3.html), [GitHub merge checks](https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/troubleshooting-required-status-checks), [GitHub pull-request API](https://docs.github.com/en/rest/pulls/pulls), [Docker Compose restart policies](https://docs.docker.com/reference/compose-file/services/).

Evidence: `verification.json` contains actual selected-file end-to-end job receipts, exact upstream Git blob identities, local mirror commits, log hashes and overlap. Run `python -m unittest -v orchestrator.test_runtime`; tests exercise SQLite claims, leases, concurrency, failures, budgets, timeouts, HTTP controls, local-coding argument/scope checks and mocked merge acceptance/rejection. Live merge and real model runs remain external blockers.
