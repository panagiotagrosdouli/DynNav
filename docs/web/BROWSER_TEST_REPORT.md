# Browser and build verification

Date: 2026-12-16. Baseline: `d30311f9627a68a01fcbfdcab26ecbe8fc26f185`.

## Actually executed

The local environment could not clone GitHub: DNS resolution failed. Two exact source files were reconstructed from GitHub connector content and checked with git hash-object: grid planner blob b6be20d0b76d246bbf02cc2b6f3a93a874ba1758 and test blob e1aa05fc8b576ad2c1c8d092382dbadbdcf6f263. Node v22.16.0: node --test tests/grid-planner.test.mjs returned 3 passed, 0 failed. The third test compares the planner with independent BFS for all 128 3x3 non-endpoint obstacle masks. This validates the unchanged planner, not the new UI or full build.

## Added, not yet verified

The new Web browser smoke workflow builds the standalone app, runs planner tests, installs isolated Playwright, launches the built Next server and checks Chromium at 390x900, 768x900 and 1440x900. It checks home navigation, grid controls, reset, obstacle injection, horizontal overflow, evidence navigation, uncaught page errors and same-origin HTTP failures. It captures real screenshots and logs in CI if execution succeeds.

At the time of this commit, full Next.js builds, browser execution, screenshot artifacts, Streamlit runtime, API integration, accessibility and performance measurements are NOT VERIFIED. No fictional screenshots or Lighthouse scores are supplied. The public homepage could not be retrieved by the available web tool; no site HTTP status was measured.
