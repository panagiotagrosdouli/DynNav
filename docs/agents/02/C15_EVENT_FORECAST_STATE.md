# Agent 02 — C15 recorded event forecasting execution state

Date: 2026-12-16. Starting SHA: `d30311f9627a68a01fcbfdcab26ecbe8fc26f185`.
Isolated branch: `ultimate/agent-02-event-forecast`. Separate from PR #527
so review of the C12 correction is not blocked by this new experiment.

## Implemented and executed

The prior C15 receipt is a one-step, teacher-forced per-cell Markov activity
audit. This batch trains six pooled logistic models (local vs leaky traces,
at 1/3/5 ms) on the same pinned 50,000-event DAVIS slider_depth excerpt.
Git blob and byte length verified against the historical source manifest:
`432a6d7972f8f6372e9e2ace965173753d804fd5`, 1,053,808 bytes. Original archive
equivalence and redistribution terms remain unverified; no raw events are
committed. A source SHA-256 beyond the verified Git blob is not claimed.

Bin size 1 ms, 10x10 pixel cells (432 cells), 170 complete bins, 78 events
discarded from the incomplete final bin. Chronological boundaries
[0,102,136,170]. Six history bins and each future target stay in their own
block. No intervening observations at 3/5 ms. Fixed 80 full-batch steps,
learning rate .3, L2 .01 (nonintercept); feature scaling, spatial prior and
weights fit on training only. Calibration scores are descriptive, not used
to tune models or thresholds. Threshold .5, NLL clipping 1e-6 for all arms.
The trace model adds exponential polarity counts, slower activity trace
and current neighbor activity. It is not a spiking neural network.

| Horizon | Test cells × origins | Persistence Brier | Direct Markov Brier | Local logistic Brier | Leaky trace Brier | Trace NLL | Trace recall |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1 ms | 12096 | .225942 | .171204 | .163651 | .139222 | .426709 | .641160 |
| 3 ms | 11232 | .231571 | .173887 | .166299 | .141632 | .433574 | .636560 |
| 5 ms | 10368 | .239969 | .172446 | .167286 | .142548 | .436248 | .643277 |

Persistence has higher recall at 1 and 3 ms; retain all metrics and training
weights in [the receipt](../../../contributions/15_neuromorphic_sensing/results/agent02_leaky_event_forecast.json).
Cell-time observations are correlated; do not treat them as independent
replicates. One 0.170345-second excerpt cannot establish cross-scene
generalization, detection of obstacles, sensor latency, control or safety.
This is event activity prediction, not human or robot trajectory prediction.

## Actual verification

- Committed experiment blob `86aa6d8c5a9e0eb8fa66442796305e36c710f38c`;
  test blob `cf43ecdb916e74b89f016464fe047bac0e3d5d33`;
  receipt blob `d4d749444e66008af15fe75ebed8aa550aec8c25`.
- V8 CPU training took 18,308 ms on initial execution; subsequently
  reloaded committed source and reproduced the complete numerical payload
  exactly. 341 receipt/replay assertions passed, including invalid/short
  stream rejection. This is not a claim that the standalone Node runner ran.
- A separate synthetic leakage check altered x coordinates by 120 pixels
  modulo 240 and inverted polarity for 10,413 test-block events only,
  preserving times. Across all three horizons, the fitted weights and
  calibration scores were bitwise unchanged and trace test scores changed:
  9/9 assertions passed. This is a mutation diagnostic, not new real data.
- No native ROS or physical tests, independent researcher reproduction,
  clean-checkout full CI or external hardware used.

Reproduce from repository root with independently obtained pinned excerpt:

```bash
node contributions/15_neuromorphic_sensing/experiments/train_leaky_event_forecast.mjs /path/to/events_chunk.txt /tmp/c15-agent02.json
node --test contributions/15_neuromorphic_sensing/experiments/test_leaky_event_forecast.mjs
```

Compare retained result excluding execution metadata, with tight numeric
tolerance across runtimes. Agent 07/12 should coordinate CI coverage;
no shared workflows modified. Agent 06 should review source terms and
independent sequence/splits, Agents 09/11 native sensing and simulation
interfaces; no claim of their approval or work. Agent 12 alone controls merge.
Resume after checking #527 and this focused PR, review feedback and exact
candidate SHA. No main merge or manual deployment performed.
