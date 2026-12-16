# DynNav autonomous runtime — single-host v1

Owner: Panagiota Grosdouli. Repository: panagiotagrosdouli/DynNav. This is a new, independent runtime, not a change to any ChatGPT automation. Development baseline: main `581b850a7a9006ddc683310bf9f8fdbe53d5251f` (2026-12-16).

## What runs

- Twelve role-specific configurations in `agents.json`. Tasks belong to one role, have a pinned Git SHA, priority, dependencies and a time reservation. A worker creates a private per-attempt shallow Git checkout and local branch. The existing specialist branches are observed, never used as writable workspaces.
- `runtime.py`: SQLite WAL and immediate write transactions, atomic claims, one active task per agent, conservative single global Codex write lock, leases and fenced completion, heartbeat, bounded audit retries, dependency ordering, daily/monthly worker-second reservations, persistent events and emergency stop. A POSIX file lock prevents a second supervisor on the same local database. Expired work is quarantined: do not infer that the old process has stopped.
- `host_cycle.py`: bounded read-only GitHub inventory of specialist heads and state blob identities, central scientific gates, PR/CI counts, revision-keyed audit assignment, optional local mirror refresh. With explicit write policy it can publish one tested checkpoint and merge one independently reviewed eligible PR per cycle. It will not execute arbitrary GitHub issue, PR or registry text as commands. Curated local Codex tasks are supplied separately.
- `github_gate.py`: collects actual PR diff, exact head/base, complete file list, check runs, statuses, workflow outcomes and reviews. A trusted independent review receipt must bind the PR, head, main and diff SHA-256. The merge gate requires current main compatibility, configured checks, exact-head independent GitHub approval, no failed observed checks, and confirmed protected main with active required-check and PR-review rules. The controller does not bypass protections; merge-queue repositories are held for the queue. Writes require `--apply` plus local policy and emergency-stop state. Current main is reported unprotected; unattended merge is deliberately blocked pending proper protections and identity setup. This gate is stricter than manual Agent 12 decisions, including external failing commit statuses.
- `publish.py`: reconstructs the remote tree from tested local checkpoint bytes, verifies exact blob and full tree SHA, creates a new runtime branch and draft PR. Never pushes to main. Publication is recorded before remote side effects; uncertain results are held for reconciliation, never blindly retried.
- `dashboard.py`: loopback operational HTML + authenticated JSON/control endpoint, showing only real database and last available monitor snapshot. The token is not included in HTML. Stop, pause/resume, retry and priority are supported. Pause drains current work and prevents new claims; global stop terminates the supervised process groups. Unknown external runtime, costs and scientific gates remain unknown. Research Studio integration is a separate Agent 05 handoff.

## Installation and bounded validation (Linux, Python 3.13, Git)

No third-party Python packages are needed for the control plane. Start with a trusted existing DynNav checkout. Use a dedicated non-root account and a private state directory outside the checkout. The database must be on a local filesystem, not a shared NFS mount. Do not copy a live SQLite database without its WAL; use the SQLite backup API or stop workers first.

From the DynNav root, run:

```sh
python3 -m unittest discover -s orchestrator -p 'test_*.py' -v
python3 orchestrator/e2e.py --receipt evidence/c03_verified_live_repeat_2026-12-16.json --output /tmp/dynnav-e2e-new
```

The E2E command creates a new isolated fixture using the exact retained receipt; it does not re-run ROS or claim independent measurement validation. The output directory must not already exist. See `verification/e2e_report.json` and `verification/REPORT.md` for the actual recorded run.

## Run the persistent queue

```sh
mkdir -p -m 700 "$HOME/.local/state/dynnav"
python3 orchestrator/runtime.py --db "$HOME/.local/state/dynnav/state.db" status
```

Copy `config/task.example.json` to a private task file, replace the zero SHA with an available reviewed source commit, and keep the task ID unique. Dependencies must already be registered. `audit` is a built-in Git-only inventory; `test` requires trusted local command vectors; `codex` requires an objective, assigned paths, acceptance and test vectors. A task `seconds` is a conservative wall-time reservation, not a dollar estimate.

```sh
python3 orchestrator/runtime.py --db "$HOME/.local/state/dynnav/state.db" add /path/to/approved-task.json
python3 orchestrator/runtime.py --db "$HOME/.local/state/dynnav/state.db" run --repo "$PWD" --workspaces "$HOME/.local/state/dynnav/workspaces" --workers 2 --once
```

Remove `--once` for the persistent scheduler. Default global budget: 3,600 reserved worker seconds per UTC day and 36,000 per UTC month; each role has 1,800/18,000. Failed attempts also consume reservations. Max 2 workers by default, configurable 1–12; one active task per agent and one Codex write task globally. No paid API provider is implemented or enabled. The paid API expenditure path is zero by design, not an external billing guarantee; electricity, existing hardware and host charges are not measured. Actual task wall time is recorded, not aggregate CPU/RSS, actual dollars or GPU utilization. CPU and per-file limits are enforced per child; use systemd/containers for aggregate memory/process/storage quotas.

### AI execution (optional, not tested here)

Install Codex CLI and a compatible local Ollama model using official documentation and verify the host can run it. `--local-codex` uses the documented local provider and workspace-write sandbox; it does not use a paid API key. The operator must first provide an isolated worker OS account/container with no sensitive files, no physical device control, restricted egress, no inherited GitHub credentials and sufficient compute. Set `DYNNAV_ISOLATED_WORKER=1` only after that isolation is established. Add a curated task modeled on `config/codex-task.example.json`, replacing the SHA, then pass `--local-codex` to the scheduler. No remote model fallback, danger-full-access, or unattended approval escalation is used. A successful local model task runs the specified tests and commits only within its isolated checkpoint; the trusted publisher verifies paths and tree before creating a draft PR. Codex availability, local inference, sandbox enforcement and actual model usage must be validated on the target host before enabling this mode. This is not a security sandbox by itself.

## GitHub monitor and optional writes

A dedicated token named `DYNNAV_GITHUB_TOKEN` must be available to the **monitor/publisher only**, not the worker. Use a fine-grained repository-limited non-bypass identity. Read-only monitor: Contents, Pull requests, Actions, Checks, Commit statuses and Metadata read as required. Publishing needs Contents/Pull requests write; the separate merge identity needs only permissions required by enforced repository rules. Never give the model the token, admin rights, deployment access or Actions write. A ChatGPT connector credential is not transferable to a local process. Use a private environment file (mode 0600) or an OS secret store; never commit it. The shipped policy has `publish_enabled=false`, `merge_enabled=false`, and no allowed reviewers.

```sh
python3 orchestrator/host_cycle.py --db "$HOME/.local/state/dynnav/state.db" --repo "$PWD" --workspaces "$HOME/.local/state/dynnav/workspaces" --directory "$HOME/.local/state/dynnav/github" --policy /path/to/private/policy.json --refresh
```

The refresh updates only local remote-tracking refs for DynNav main and twelve configured branches. New observed revisions are queued as safe audit tasks only if the objects exist in the local checkout. Existing registry assignments remain the authoritative engineering scope; import model/test tasks only through trusted curated local files, not automatic remote prompt execution. No new expensive CI job is dispatched. Latest CI sample and potentially obsolete PR-run candidates are advisory; do not cancel started scientific evidence runs. The existing canonical CI, documentation and contribution workflows already use PR-specific concurrency; the new contract workflow is targeted by path, read-only, no dependencies installed, no scheduled trigger. Existing shared workflows are unchanged.

For exact review packets:

```sh
python3 orchestrator/github_gate.py packet --pr 525
```

Only after independent semantic/scientific/security/evidence/regression review, retain a receipt using `config/review.example.json` with the actual packet values and genuine outcomes in a private monitor directory as `<PR-number>.json`. Configure the real required check names and allowed independent reviewers. GitHub reviews must be from an identity other than the PR author and match the exact head; unresolved requested changes block. Require enforced main rules, a non-bypass identity, verified current main push checks and a current review receipt. Only then enable the relevant policy flags and `--apply`. The cycle performs at most one merge per invocation, verifies the returned main SHA, and blocks further writes if current main checks are not verified. A changed main or PR head invalidates the review. The REST merge uses expected head SHA; GitHub rules must enforce compatibility/reviews at the server to cover races. Never use administrator bypass. For uncertain write outcomes, inspect the remote state before retrying. No automatic arbitrary conflict resolution or fabricated AI review is implemented. Resolve conflicts in the owner branch with actual tests, then re-review.

## Authenticated dashboard

Set `DYNNAV_DASHBOARD_TOKEN` using your local secret manager or private env file; minimum 32 characters. Run:

```sh
python3 orchestrator/dashboard.py --db "$HOME/.local/state/dynnav/state.db" --github-snapshot "$HOME/.local/state/dynnav/github/host.json" --port 8765
```

Open `http://127.0.0.1:8765` locally. `/status` and `/control` require a bearer token. No public admin endpoint. Use TLS and an authenticated server-side proxy if Agent 05 integrates Research Studio; never embed the bearer token in a frontend bundle. Do not expose this development HTTP server directly to the Internet. Stop can be issued via the dashboard or CLI:

```sh
python3 orchestrator/runtime.py --db "$HOME/.local/state/dynnav/state.db" control stop
```

Stop persists across restarts. Already-sent GitHub requests cannot be recalled. To resume, ensure workers have stopped, reconcile expired or uncertain work, then `control resume-all` and restart the service. `control reconcile TASK_ID` is local-operator-only and means the operator has confirmed the orphan process and external side effects are gone; then `control retry TASK_ID` allows bounded retry (max three attempts). Never reconcile by elapsed time alone. A pause is not a remote ChatGPT-session control.

## Deployment options (prepared, not installed)

- **Existing Linux computer:** no new service subscription; host must remain on, connected for monitor and model as applicable. User systemd files in `deploy/` assume checkout at `~/DynNav`; adjust paths. Review and copy the units to `~/.config/systemd/user/`, place the private `github.env`, `dashboard.env`, and copied policy in `~/.config/dynnav/`, then reload and enable the worker, monitor timer, and optional dashboard. The timer is a real 30-minute host schedule and is independent of ChatGPT limits. For unattended operation after logout, an administrator must enable a supported lingering user service or use a properly managed system service. If the machine powers off, workers stop.
- **Docker host:** use the provided `Dockerfile` and `compose.yaml` from the `orchestrator` directory; set `DYNNAV_CHECKOUT` to an existing absolute checkout. `docker compose up -d --build` is an operator action after reviewing the image/host. The default container has no network, no credentials, read-only source/root, resource ceilings and persistent state. It runs deterministic tasks only. An isolated authorized host monitor and model runtime are separate. Docker is not installed or tested here.
- **Already-authorized always-on server:** use the systemd or container setup with dedicated identity and private state. Can run after ChatGPT closes and the owner's personal computer powers off **only if the server itself stays up**. No server has been provisioned; cost depends on existing allocation or provider, and no new paid service is authorized. Multi-host distributed workers require a different coordination design (e.g. transactional server DB plus host fencing); do not place this SQLite queue on a network share.

## References checked 2026-12-16

- SQLite transactions: https://sqlite.org/lang_transaction.html
- Codex non-interactive CLI: https://developers.openai.com/codex/noninteractive
- Codex CLI command reference: https://developers.openai.com/codex/cli/reference
- GitHub REST pull request endpoints: https://docs.github.com/en/rest/pulls/pulls
- Required status checks: https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/collaborating-on-repositories-with-code-quality-features/troubleshooting-required-status-checks
- Workflow concurrency: https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-workflow-concurrency
- Docker Compose services: https://docs.docker.com/reference/compose-file/services/

See `SECURITY.md` for boundaries. The infrastructure is an executable, locally validated first version; not an activated 24/7 twelve-model deployment. No existing automation has been modified.
