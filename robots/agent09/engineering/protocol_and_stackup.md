# Host command protocol V2 and axial stack sensitivity

Session starting SHA ebe6cafd3967e3d4813adb31f9b351db8b37a7b0; base main d30311f9627a68a01fcbfdcab26ecbe8fc26f185. Scope: Agent 09 owned subtree, non-actuating.

## Reproduce

```sh
g++ -std=c++17 -Wall -Wextra -Werror -pedantic -fsanitize=undefined -fno-sanitize-recover=all robots/agent09/firmware/guard_v2.cpp -o /tmp/guard-v2
/tmp/guard-v2
g++ -std=c++17 -DNDEBUG -O2 -Wall -Wextra -Werror -pedantic robots/agent09/firmware/guard_v2.cpp -o /tmp/guard-v2-release
/tmp/guard-v2-release
python robots/agent09/engineering/stackup.py
```

Actual local GCC 14.2.0: both builds 32/32 checks passed; no UBSan diagnostics. Original 30-check prototype passed, then added source-issued expiry and non-monotonic issued timestamp checks; final 32-check version passed. Source blob 5295d2d334d4c28ffe98e7135e9fedebc87b29ed. No test assertions removed under NDEBUG (explicit abort). Same checks, not independent samples. V1 preserved. Session IDs strictly increasing within a process; not durable across reboot. Proposed 100 ms acceptance window, 200 ms source/receive expiry, ±0.2 m/s target bound. Common monotonic clock assumed; cross-device synchronization and freshness mapping not established. integrity_ok is supplied by caller, not a CRC, MAC, authorization or anti-replay guarantee. No wire protocol, hardware watchdog, I/O, braking, actuator test, integration or certification. Agent 03 contract review pending; Agent 07 independent reproduction pending.

Stackup script blob 65c25ada3dce58a226572f5e1170bec38b3d5019. Six uncertainty cases, 64 corner evaluations per case, five assertions executed and passed. Independently perturb each absolute nominal axial interface coordinate by +/- delta; not a measured distribution, not actual tolerance allocation. Both engagements nominal 13 mm; +/-0.50 mm coordinate error yields 12..14 mm, +/-0.60 yields 11.8..14.2 mm, +/-0.75 yields 11.5..14.5 mm and fails upper insertion screen; +/-1 yields 11..15 mm and fails. All positive-clearance checks pass in this limited model. Minimum engagement, torque capacity, independent tolerance correlations, manufacturing datums, fit, shaft axial retention and supplier minimum grip remain unverified. No manufacturing acceptance; retain prior R1 fault torque and faceplate web blockers. Supplier maximum insertion is the previously documented R1 candidate value, not newly researched.

External integration blockers: PR #520 Codex review failed due to usage limit and Vercel automatic preview failed due to quota. No paid changes or review retrigger. No central registry found on main. Agent 12 owns merge, Agent 05 deployment, Agent 07 QA. Acceptance for preliminary integration: reproduce final source tests and prior scoped CAD, preserve failure boundaries, verify mandatory checks. No independent review inferred.

Next: define a transport-independent command lease and reboot epoch with Agent 03; choose qualified MCU/clock interface; actual shaft/faceplate/bearing redesign with verified minimum engagement, bearing retention and material. Physical validation BLOCKED_EXTERNAL.
