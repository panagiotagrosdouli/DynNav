# DynNav private operator monitor (Agent 05 candidate)

Starting Agent 05 revision: 0e8af8daf63fd055b47a3e044d7e1425c1c83ae5. This stacked work package does not change PR #518's existing candidate. Agent 12 owns runtime selection and integration. This follow-up adapter targets provisional Agent 12 #564 at dc395f168c66403116098b059ed7340af42016e2, schema dynnav-monitor-v1. No claim that this runtime is selected or running.

## Local setup

After Agent 12 approves a compatible runtime, start its loopback /api/monitor-status server on port 8765 using a private DYNNAV_MONITOR_TOKEN (32+ characters). Set that token and a separate strong DYNNAV_DASHBOARD_PASSWORD (32+ characters) in the dashboard process environment through a trusted secret mechanism. Never commit or put them in NEXT_PUBLIC variables.

From the repository root, run python -m apps.agent_monitor.server --port 8766 --upstream-port 8765 and open <http://127.0.0.1:8766/> on the same host. Authenticate as operator with the private password. Reload for the latest recorded snapshot. The dashboard reads only the local authenticated endpoint; it does not manage or start workers. No remote exposure or TLS termination is configured. HTTP Basic is for the local loopback use only. No public admin routes, cross-origin requests, token forwarding to the browser or raw results. The operator CLI remains the authorized control plane; do not expose this service publicly. No live costs, actual checkouts or scientific outcomes are inferred from configuration.

For an explicitly local Research Studio build, set NEXT_PUBLIC_DYNNAV_OPERATOR_MONITOR_URL=<http://127.0.0.1:8766/>; it is a link, not a credential. The /agents page otherwise shows unconfigured status. Existing Next static export remains unchanged. This branch is stacked on the current Agent 05 web PR to avoid rewriting its queued candidate.

## Verification

The versioned adapter rejects unknown schemas and timestamps older than 60 seconds or more than 5 seconds in the future. Blocked tasks, quarantines and archived simulation mission outcomes are displayed separately. Unknown provider costs remain unknown. New and updated fixture tests are authored but not executed for this revision; cross-runtime integration and fresh CI remain required. The historical results below apply to the prior Agent 09 adapter only.

Python 3.13.5: python -m unittest discover -s apps/agent_monitor/tests -v — 5 passed, 0 failed (2.040 seconds). Real loopback HTTP calls tested Basic authentication, server-side upstream bearer, no redirects, Host restriction, 503 on unavailable state, 405 for writes, escaped output and withheld raw result fields. Upstream is a test fixture matching the inspected reference schema, not a live coordinator.

Node v22.16.0: node --experimental-strip-types --test apps/web/tests/operator-monitor-url.test.mjs — 3 passed, 0 failed. No full Next build, browser rendering, actual coordinator DB integration, public deployment or independent QA verified. Local DNS and CI capacity limitations remain. Read-only UI does not satisfy authenticated start/pause/priority controls until Agent 12 defines and validates the canonical control API. Agent 07 security review required before expanding access. No existing ChatGPT automation changed, no paid resources, no workflow dispatch, no merge.

---

## Navigation

- [DynNav project root](../../README.md)
