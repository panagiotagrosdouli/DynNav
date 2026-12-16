# DynNav autonomous infrastructure — single-host pilot

Status: bounded local runtime validated; **not deployed, not a 24/7 service, not twelve live AI agents**. The existing scientific ExperimentService, existing agent branches, registry, automations and workflows are not replaced. This package is independent of ChatGPT scheduled-task slots. It does not bypass Codex/OpenAI usage limits.

## Install and run

Use an authorized Linux host, Python 3.11+ (validated on 3.13.5), Git, local writable disk and a dedicated OS account. No third-party Python package is required for this pilot. From the repository checkout containing this package:

```bash
python -m unittest discover -s orchestrator/tests -v
python -m orchestrator add docs-audit 04 audit --resource documentation --paths orchestrator/roles.py
python -m orchestrator add qa-audit 07 audit --resource quality --paths orchestrator/core.py orchestrator/scheduler.py
python -m orchestrator run --workers 2 --once
python -m orchestrator status
```

Task IDs are unique. Change IDs for new work; do not silently duplicate a completed task. Add `--depends docs-audit` to a new task if it requires that result. A lower numerical priority runs first. Queue and attempt outputs live under `~/.local/state/dynnav` by default; `--db` before the subcommand selects another local database. Use the same database and worker limit for all supervisor processes. Do not copy a live DB onto network storage or start a second independent database against the same writable package.

For a continuous local supervisor, omit `--once`. On an authorized network-enabled host, `python -m orchestrator run --monitor-every 1800` adds a bounded periodic Agent 12 GitHub snapshot. No GitHub workflow is scheduled by this package. The monitor uses at most three bounded GETs per attempt; claims are spaced by at least 300 seconds, a new scheduled monitor is not queued while one is outstanding, and failed scheduled jobs are not retried within that slot. It samples up to 100 open PRs and 50 runs; not a complete history or per-PR approval record. A read-only repo-scoped `DYNNAV_GITHUB_READ_TOKEN` is optional for public reads; do not place secrets in task payloads, source or logs.

## Task isolation and recovery

The 12 role configurations in `roles.py` include role prompts, ownership scopes, planned branch and attempt workspace templates, acceptance criteria and zero model budgets. `workspace.py` prepares real local Git worktrees on a pinned DynNav commit and unique `autonomous/agent-XX/task` branch without pushing or modifying main. Example (replace the source SHA with the exact authorized commit):

```bash
python -m orchestrator.workspace --repo "$HOME/DynNav" --state "$HOME/.local/state/dynnav" --agent 01 --task review-c04 --source 581b850a7a9006ddc683310bf9f8fdbe53d5251f --objective 'Review C04 return certificate assumptions'
```

Worktrees share Git metadata; they are not security sandboxes. Reserve exclusive ownership in the existing master registry before any writable specialist work, because the local queue cannot lock other ChatGPT sessions. The executable handlers in this pilot are read-only file audit and GitHub monitoring. Attempt directories, task state and result files are distinct. Model-enabled coding workers, automatic commit/push and registry-to-queue assignment require a further sandboxed provider integration and independently reviewed acceptance policy; branch templates do not imply actual live remote sessions.

SQLite rollback-journal transactions use BEGIN IMMEDIATE and unique active-agent/resource indexes. A single canonical resource name is required per work package. Exact resource-key exclusion is not automatic path-overlap detection. Leases and random fencing tokens reject stale completions. A normal failed subprocess retries with bounded backoff (maximum five attempts, default two). A preparation failure before spawn records a failed attempt without stopping unrelated workers. An uncertain spawn outcome or a crashed/expired worker is quarantined and keeps the resource locked; recovery requires proof the prior process has stopped. Inspect the host/service cgroup and the preserved attempt before using `python -m orchestrator recover TASK_ID --worker-confirmed-stopped`. Never use the flag merely because the lease expired. The scheduler cannot prove orphan termination on other hosts. Dependencies must already exist, which prevents cycles through the add interface; a failed prerequisite blocks its children.

Emergency stop: `python -m orchestrator control stop`. It prevents further claims and the live supervisor terminates active local child process groups on its next control check. `control resume-all` resumes claiming; `control pause --agent 03` prevents new Agent 03 claims; `control resume --agent 03` releases that pause. `control restart --task TASK_ID` permits an explicit retry of a failed task, not a quarantined one. `control priority --task TASK_ID --priority 1` changes queued priority. Use a single host/service cgroup and inspect running processes before any emergency recovery. Never assume a stopped scheduler has stopped a separate agent or external process.

## Monitoring and security

Start the local dashboard with a random operator token of at least 32 characters set securely in `DYNNAV_OPERATOR_TOKEN`, then run `python -m orchestrator dashboard`. Open http://127.0.0.1:8765/ and enter the token locally. The token is not stored in browser persistence. API reads and administrative mutations require the bearer token; the listener is loopback-only and no CORS or public exposure is configured. Do not publish this development HTTP service, expose it directly on a shared/untrusted network, or embed the token in Research Studio frontend assets. Agent 05 owns authenticated Research Studio integration; use a server-side authentication/authorization layer and sanitized read-only state before production integration. Status displays actual recorded attempts, heartbeat timestamps, results, recent audit events and reservation totals; branch templates are marked as configured, actual provider charges are unknown, and remote active-agent states are not inferred. Pause does not interrupt an already running job; emergency stop does.

Audit handlers are trusted code and accept a bounded list of existing paths under a trusted checkout. They hash files and parse Python syntax, not execute arbitrary repository code. No API credentials are inherited by audit subprocesses. Run only trusted local enqueuers and a trusted repository, keep DB/attempt folders private, and add retention/backups and disk quotas before long-term operation. The API reservation ledger is integer micro-USD with daily/monthly caps; default caps are zero and there is no paid model handler. The ledger is a reservation, not provider billing enforcement; provider cost is null until verified. No paid fallback, credit purchase or cloud resource is enabled.

## GitHub review and CI policy

`python -m orchestrator.merge PR_NUMBER /private/review-receipt.json` is dry-run by default. The trusted local reviewer must supply exact head and current main SHA, `diff_sha256` from the complete fetched text file list (canonical JSON SHA-256), explicit `required_checks` names, and truthful booleans `diff_reviewed`, `science_reviewed`, `security_reviewed`, `approvals_verified`, `protection_verified`, `current_main_tested`. Never derive these approvals from an untrusted PR description or a worker's self-report. The driver also retrieves actual GitHub diffs, latest independent exact-head approvals, server protections, base ancestry and checks. It holds on truncation, missing protection visibility, unprotected/non-strict main, failed/skipped/pending checks, missing approval, or stale revision. Server-side strict checks and required reviews with no bypass are prerequisites to opt-in `--apply`; use a separate repo-scoped non-bypass `DYNNAV_GITHUB_MERGE_TOKEN`. The read token may need administration read permission to inspect protections, not administration write. Never grant a general-purpose worker the merge token. Server protection is essential because the REST merge call pins the head but not the base. The driver rechecks main/head, uses the expected head SHA, and rereads main after a merge. Post-merge CI remains unverified until separately inspected. There is no automatic production merge loop in this pilot; an authorized coordinator must provide a reviewed receipt and opt in. If the merge response is ambiguous, inspect the PR and main before retrying. Do not change branch protection to make the driver pass.

The existing canonical CI and documentation workflows already have per-PR concurrency, cancel-in-progress for PRs, and CI pip caching. The observed latest 50 workflow runs had 43 queued, 5 pending, 2 completed. `python -m orchestrator.ci_plan` is a read-only candidate planner for obsolete queued CI/docs PR runs with a demonstrable current-head replacement. It cannot cancel and excludes manual, running, ambiguous and research-experiment jobs. Recheck exact refs and coordinate actual workflow changes/cancellation with Agents 07/12; never discard unique experiment evidence. No new Actions schedule or workflow change is introduced.

## Deployment options

- Local Linux: run the supervisor in a terminal; it stops if the host powers off. The included `dynnav-orchestrator.service` is a user-systemd template, assuming checkout at `~/DynNav`; inspect paths, copy to the user's service directory and enable only on the authorized host. An appropriate user service/linger configuration is required for logout persistence. It has restart-on-failure and cgroup shutdown, but this template has not been installed here.
- Docker: `docker compose -f orchestrator/compose.yaml up -d` is an offline audit-only deployment template. It uses a non-root user, a read-only repo mount, persistent state volume, no network, no published port, restart policy and CPU/RAM/PID limits. Docker is not installed here; validate build/runtime on the target before relying on it. Do not run network monitor or model tasks in the offline container. Use a separate approved configuration with restricted outbound access for monitoring if needed. No Docker socket mount.
- Existing authorized server: run the same single-host queue on a persistent local disk with process supervision. This is the option that can remain running when the owner's computer and ChatGPT are closed. There is no provisioned always-on host in this session. Costs depend on the existing host, electricity and authorized provider usage; no vendor or paid instance selected. Multiple hosts require a different transaction/lease/fencing store and remote worker identity; do not share the SQLite file over a network.

Codex CLI supports scripted `codex exec`, explicit sandbox controls, JSONL and resume. It requires a verified local installation and authorized model capacity. Do not copy subscription authentication to public-repository CI; official documentation warns against that workflow. Provider-managed costs and quotas must be verified before an AI worker is enabled. No CLI, Docker, persistent server, model credential or paid capacity was available in the implementation environment. A local model provider may be evaluated on an authorized host; no model is installed or downloaded by this package. Until a least-privilege model adapter and cost enforcement are independently validated, the queue will not invoke model-generated code or shell commands.

## Official references checked on 2026-12-16

- OpenAI Codex non-interactive mode: https://developers.openai.com/codex/noninteractive
- Authentication: https://developers.openai.com/codex/auth
- Shared limits: https://help.openai.com/en/articles/20001625-understanding-chatgpt-and-codex-shared-usage-limits
- GitHub Actions concurrency: https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-workflow-concurrency
- GitHub pull requests and merge: https://docs.github.com/en/rest/pulls/pulls
- GitHub branch protection: https://docs.github.com/en/rest/branches/branch-protection
- SQLite same-host WAL restrictions: https://sqlite.org/wal.html (this pilot uses the default rollback journal, not WAL).
- Docker Compose resources and restart policy: https://docs.docker.com/reference/compose-file/services/

See [verification report](VERIFICATION.md). This is an infrastructure pilot, not a scientific C00-C27 completion claim.
