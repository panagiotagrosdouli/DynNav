# Researcher runtime and evidence integrity

The Researcher UI executes the existing four-planner **synthetic objective
ablation**, not the publication-facing C00 history-aware or C01 native Nav2
planner. It has no authorization layer or durable experiment reload; bind the
API locally and use a separate artifact root for each server instance. Do not
deploy this unauthenticated experiment execution API publicly.

This change protects configuration/terminal state, prevents concurrent duplicate
execution and accidental overwriting of previously retained experiment
directories, catches runner-factory initialization failures, validates edited
JSON at the backend, exposes cancellation, and marks unimplemented session and
navigation controls as disabled. Cancellation is cooperative at planner-call
boundaries, not a physical emergency stop. A fresh artifact root is required to
reproduce an existing experiment in a new process. No scientific metric or
planner is changed. The minimum per-method run count is not presented as a
paired sample count.

[Runtime workflow](../.github/workflows/researcher-runtime.yml) starts the
actual FastAPI and static Next.js export on localhost and drives Chromium
through compile, rejected invalid JSON, corrected configuration, execution,
result rendering and hash-checked artifact retrieval. It also builds the
Streamlit Docker image and checks canonical imports and HTTP health.
The container health check is not a full Streamlit browser test.
The [paper workflow](../.github/workflows/paper-build.yml) separately checks
citation keys, selected manuscript claims and PDF compilation with recorded
source revision. CI outcomes must be verified before reporting a pass.

Remaining product gates: persistent session storage and safe artifact reload,
authentication and per-user authorization/quotas before remote deployment,
restart/multi-worker design, complete browser tests for other dashboard
pages and web surfaces, and separate research workflows for C00–C27.

## Additional preflight failures

The initial paper job rejected three G1–G5-only references in the shared bibliography. The check now requires every citation in either draft to resolve and every shared entry to be used in at least one draft; it reports the extension-only entries explicitly. This does not validate DOI metadata or establish novelty. The web portal's catalog check found stale generated metadata; regenerate the committed catalog from the canonical registry and tracked paths, retaining its strict check. Both repairs require rerun evidence.
