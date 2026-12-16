# Browser and build verification

Date: 2026-12-16. Baseline: `d30311f9627a68a01fcbfdcab26ecbe8fc26f185`.

## Actually executed

The local environment could not clone GitHub: DNS resolution failed. Two exact source files were reconstructed from GitHub connector content and checked with git hash-object: grid planner blob b6be20d0b76d246bbf02cc2b6f3a93a874ba1758 and test blob e1aa05fc8b576ad2c1c8d092382dbadbdcf6f263. Node v22.16.0: node --test tests/grid-planner.test.mjs returned 3 passed, 0 failed. The third test compares the planner with independent BFS for all 128 3x3 non-endpoint obstacle masks. This validates the unchanged planner, not the new UI or full build.

## Added, not yet verified

The new Web browser smoke workflow builds the standalone app, runs planner tests, installs isolated Playwright, launches the built Next server and checks Chromium at 390x900, 768x900 and 1440x900. It checks home navigation, grid controls, reset, obstacle injection, horizontal overflow, evidence navigation, uncaught page errors and same-origin HTTP failures. It captures real screenshots and logs in CI if execution succeeds.

At the time of this commit, full Next.js builds, browser execution, screenshot artifacts, Streamlit runtime, API integration, accessibility and performance measurements are NOT VERIFIED. No fictional screenshots or Lighthouse scores are supplied. The public homepage could not be retrieved by the available web tool; no site HTTP status was measured.

## API client verification — 2026-12-16

Pinned implementation commit: ddc4f9981a3f75449413325d750600e63996ea4f. Node v22.16.0, isolated scratch directory. Reconstructed exact connector text and verified git hash-object: apps/web/lib/api.ts 7b1bda8d35143a82773e69345ea6c5cba87c62c9; apps/web/tests/api-client.test.mjs 406807c1dc7e145bc32e253b053537fc6cd4ea90. Command: node --experimental-strip-types --test apps/web/tests/api-client.test.mjs. Actual outcome: 7 passed, 0 failed, 0 skipped, 510.038854 ms runner duration (not a performance benchmark). Tests use a real ephemeral loopback HTTP server, not the actual FastAPI service. They cover URL configuration, missing configuration, GET headers, JSON POST, validation and non-JSON errors, header/body timeout, and caller abort. No independent reproduction, browser runtime, full application build, simulation, recorded-data, or physical validation is inferred from this result.

At sampled head ddc4f9981a3f75449413325d750600e63996ea4f, five PR workflows were queued or pending: Researcher runtime 49758827896, Web browser smoke 49758827819, CI 49758827871, Documentation integrity 49758828000, Web portal 49758827958. At previous head 986cc14958cce4f435b8745911654da4b848f245, CI and Documentation integrity were cancelled; those runs cannot establish a pass. Full clone remains blocked by DNS (git ls-remote failed: Could not resolve host: github.com). No duplicate workflow dispatch.
