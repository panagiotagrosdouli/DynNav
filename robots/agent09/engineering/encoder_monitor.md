# Host encoder counter monitor — 2026-12-16

Pinned branch start b53c8964e7bfe9f841048ca7054be44e5ccb47fe; observed main 581b850a7a9006ddc683310bf9f8fdbe53d5251f. Agent 09 owned firmware only. No target MCU, GPIO or actuation. Candidate Pololu 4755 output quadrature count is the previously documented 6533 counts/revolution; this is not newly measured or independently checked in this session. Assumed 32-bit cumulative counter, local monotonic millisecond clock, diagnostic maximum 150 rpm (not a certified physical speed limit), acceptable sample interval 1..100 ms inclusive. Modulo subtraction maps to signed shortest delta, rejecting half modulus; actual movement must be far below half modulus per sample. Quantization allowance is ceil(expected counts)+1. Fault result carries zero numeric placeholders with explicit fault status, never valid zero speed. Callers must inspect status and independently inhibit motion; no integration with guard V2 yet. Tick must be called by scheduler to detect missing samples; no actual scheduler implemented. Reset only with local authorization/health and nondecreasing last accepted clock. Clock reset across reboot, hardware encoder faults, lost edges and stuck-at-zero cannot be established from counter alone. No hardware protection or stopping guarantee.

## Actual execution

GCC 14.2.0 (Debian 14.2.0-19), local x86 host:

```sh
g++ -std=c++17 -Wall -Wextra -Werror -pedantic -fsanitize=undefined -fno-sanitize-recover=all robots/agent09/firmware/encoder_monitor.cpp -o /tmp/encoder-debug
/tmp/encoder-debug
g++ -std=c++17 -O2 -DNDEBUG -Wall -Wextra -Werror -pedantic robots/agent09/firmware/encoder_monitor.cpp -o /tmp/encoder-release
/tmp/encoder-release
```

Both final builds printed `10031 encoder host checks passed`, exit 0, no UBSan diagnostics. 31 explicit checks plus 10,000 seeded generated samples (seed 9042); identical suite twice, not 20,062 independent trials. Explicit tests include forward/backward wrap, ambiguous half range, bounds, stale/no sample, invalid health, local reset, clock rollback including between tick and update. Initial 10020 checks passed; added timeout tick (10025), identified gap in monotonic tracking between ticks by inspection and corrected with separate clock state, then final 10031 passed. No failed test suppressed. Tested source blob 0d3171516e477c5ec36423d2602062c9b46bbf0c. Unit-level host tests only. Independent reproduction pending Agent 07/12; Agent 03 contract integration pending.

PR #520 at session start reported open, non-mergeable (reason not established) and multiple queued GitHub checks; main advanced. Codex and Vercel quota blockers unchanged, no retries or deployment. Agent 12 handles integration/conflicts/checks. Physical validation BLOCKED_EXTERNAL. No scheduler created. Next: isolate reusable monitor and guard interfaces, joint host tests, target timer selection/validated clock, independent hardware safety review. No change to other owners' files.
