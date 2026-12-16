# Agent 11 — autonomous infrastructure simulation worker

Session date: 2026-12-16. Source baseline: `581b850a7a9006ddc683310bf9f8fdbe53d5251f`. Isolated branch: `ultimate/agent-11-orchestration-foundation`. This is a supplemental checkpoint for the infrastructure work package, not a replacement for the [simulation state in PR #521](https://github.com/panagiotagrosdouli/DynNav/pull/521). Agent 12 owns the central orchestration registry, locks, scheduler, and merge engine; Agent 05 owns the Research Studio UI; Agent 07 owns independent security/QA review.

## Coordination and technology selection

At discovery, main contained a different experiment-specific orchestrator (dynnav/researcher/orchestrator.py), not a 12-agent scheduler. Two live central-infrastructure claims already existed: [#547](https://github.com/panagiotagrosdouli/DynNav/issues/547) and [#548](https://github.com/panagiotagrosdouli/DynNav/issues/548). Both were notified to avoid competing central implementations. Agent 11 owns only the read-only simulation adapter below. No shared registry, workflow, application, or other agent branch changed. Agent 12 must reconcile the two central claims and review the integration contract. No assumption of acknowledged cross-chat messages.

Official documentation inspected:
- https://developers.openai.com/codex/noninteractive — optional non-interactive Codex worker on an authorized host; authentication, sandbox and actual quota still required.
- https://developers.openai.com/api/docs/guides/spend-limits — provider limits separate from local accounting; no paid API activity authorized.
- https://www.sqlite.org/lang_transaction.html and https://sqlite.org/wal.html — transactions for same-host atomic scheduling, WAL not a cross-host network-filesystem lock.
- https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax — concurrency groups and path filters, subject to required checks.
- https://docs.github.com/en/rest/pulls/pulls — exact-head merge and protections must remain in coordinator scope.
- https://mcap.dev/spec — bounded record framing and uncompressed chunk parsing implemented here, not full format or CDR validation.

Fleet run 49755347497 at session start: contracts + three simulation jobs succeeded, one simulation failed, one running, 22 queued. Latest snapshot: contracts + four simulation jobs succeeded, one simulation failed, one running, 21 queued. No new CI dispatch or cancellation. No GitHub Actions primary agent runtime introduced.

## Implemented worker and integration contract

`tools/agent11_orchestrator_worker.py` is a standard-library Python 3.11+ entrypoint. Code and test Git blobs matched exact local executed files: `3571a76a30e7f6d463e7bf48209f11143c76bac7` and `c91ac053c43575bcb20b98b7c1db3d53560e0e61`.

One approved task JSON per invocation, kind `dedicated-mcap-audit-v1`; examples in `tools/agent11_worker_tasks/`. Scheduler must supply an immutable, trusted read-only input directory and task manifest, not an arbitrary command or URL. Archive must be a basename, with expected digest, source revision, run ID and contribution. Verify GitHub artifact ID and digest via the trusted connector/API before enqueueing; the local worker does not query GitHub. Launch a fixed argv without shell, from a pinned trusted code revision. Do not execute repository-supplied commands or pass GitHub/OpenAI credentials to this worker. Give it its own read-only input mount and bounded subprocess time/memory (suggest 30 seconds, 256 MiB or more after measuring host behavior); capture one stdout JSON receipt; preserve stdout and exit code with task ID, revision, attempt and lease token. Use coordinator fencing before accepting result; discard stale attempt completion. No persistent locks, scheduler or worktree mutation inside this read-only adapter.

```bash
python tools/agent11_orchestrator_worker.py --input-root /trusted/artifacts --task tools/agent11_worker_tasks/c03.json
python tools/agent11_orchestrator_worker.py --input-root /trusted/artifacts --task tools/agent11_worker_tasks/c04.json
python -m unittest discover -s tools -p 'test_agent11_orchestrator_worker.py' -v
```

Exit 0 = scoped artifact checks verified, not mission success. Exit 2 = reject malformed or inconsistent input/evidence; do not retry unchanged. Exit 3 = unsupported compressed MCAP, not a pass. Worker does not access network, launch subprocesses, extract ZIP files, mutate repository files, actuate hardware, or use API credits. Bound archive 64 MiB, expanded total 128 MiB, member 32 MiB, 512 entries, 2M counted MCAP data records per file. No arbitrary ZIP path, symlink entry, encrypted member or duplicate name. SHA-256 verified before and after read; ZIP CRC; source/run/contribution consistency; internal bag and video hashes; uncompressed MCAP record counts compared with recorder JSON. No claim of full MCAP schema/index/data-end/summary CRC validation, YAML semantic verification, video playback, CDR decoding, scientific mission validation or physical validation. Archive metadata may be internally consistent but does not independently establish a scientific claim. Chunk CRCs not provided in actual archives; they remain explicitly zero checked.

## Actual verification

Executed Python compilation and `python -m unittest discover -s tools -p 'test_agent11_orchestrator_worker.py' -v`: **17 tests passed, zero failures/errors, 1.897 s**. Synthetic fixtures include valid and failed mission preservation, wrong source/run/digest, path escape, unsafe ZIP members, size caps, altered video bytes, malformed MCAP, chunk CRC failure, undefined channel, unsupported compression, contradictory status, duplicate JSON key, bool ID and CLI error codes. Not simulation experiments.

Retrieved original artifacts using GitHub connector, and verified their advertised digest and head with live artifact metadata. Actual two CLI invocations both exited 0; repeated in a bounded two-process parallel run (ThreadPoolExecutor launching two Python subprocesses with 10 s timeout), both exited 0, wall elapsed 1.135 s. Not a scheduler or lease integration test.

| Artifact | Archive SHA-256 | Records | Internal hashes | Reported mission |
|---|---|---:|---:|---|
| [C03 16980028279](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49755347497/artifacts/16980028279) | c5a23cd7ea53e116a6657bbbba4696eb2839f18c45d3a371919212d1457f3980 | 10416 | 6 | FAIL (exit 1) |
| [C04 16978613611](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49755347497/artifacts/16978613611) | 00b87a94cb1fda60a5759554cab0611260ad52949cb176dc76f31a754783989d | 6449 | 6 | PASS (exit 0) |

Both artifacts source `f8bd77fa0bb6d4db4cb416f1ca4f218fee339135`. C03 4 chunks, C04 2 chunks, both with unset chunk CRCs. All counted topics matched recorder JSON. Scope limited to dedicated C03/C04/C07 archives with recorded mission and video manifests; C07 not yet exercised on an original artifact. C01 and other contribution-specific formats are not supported. New simulator runs, physical trials, paid API requests and automatic merges in this session: zero.

## Remaining gates and handoff

- Agent 12: choose one central runtime; register this fixed worker adapter only after review; demonstrate actual atomic leases, retry isolation, durable receipts and shutdown using its real task input. Do not infer this adapter provides those services.
- Agent 05: integrate authenticated status fields after review; never label integrity verified as mission passed. Agent 07: independently review parser bounds, filesystem assumptions, and exact blob tests.
- Agent 11: exercise more actual dedicated artifact formats when available, preserve failed archives and scope boundaries. Live Gazebo and complete combined-branch checks still unavailable.
- Local runtime Python 3.13.5, git 2.47.3; no Codex CLI, Docker, OPENAI_API_KEY, GH_TOKEN or GITHUB_TOKEN; API GitHub DNS resolution failed. GitHub connector works for explicit repo operations only. No persistent host or 24/7 execution activated. Existing ChatGPT automations untouched; no paid services or quota circumvention. A network-enabled persistent authorized host, installed worker engine, coordinated task leases and credentials/budget verification remain prerequisites. Do not merge this PR as Agent 11.

Latest commit: resolve this branch head when resuming; no self-referential commit hash asserted.
