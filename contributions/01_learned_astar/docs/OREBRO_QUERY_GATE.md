# C01 query-gated learning: exploratory Örebro replay

The gate predicts relative expansion reduction over Euclidean tertiary tie-breaking from four query geometry features (absolute horizontal and vertical displacement, Manhattan length, displacement balance). Ridge regression uses 144 exposed development queries from Intel and MIT with the existing cross-site rankers. Targets are clipped to [-1,1]; standardized features, 1000 gradient steps, L2 0.1, activation threshold 5%. The same gate is applied separately to both frozen ALT-16 rankers. No test-time BFS label is used for the decision. Örebro is already exposed; this is not prospective validation. The threshold is an expansion proxy, not a latency guarantee.

## Results

96 queries, 576 fresh searches; each reproduced stored expansion counts for the selected method and returned BFS-optimal cost with path validation.

| Method | Mean expansions | Saving vs Euclidean (%) | Inference calls | Active queries |
|---|---:|---:|---:|---:|
| classic | 177.67 | -11.17 | 0 | 0 |
| euclidean | 159.81 | 0.00 | 0 | 0 |
| learned_Intel Research Lab_lazy | 165.22 | -3.38 | 17908 | 96 |
| learned_Intel Research Lab_gate | 159.81 | 0.00 | 0 | 0 |
| learned_MIT CSAIL_lazy | 162.18 | -1.48 | 18913 | 96 |
| learned_MIT CSAIL_gate | 159.81 | 0.00 | 0 | 0 |

## Timing pilot

Five randomized-order warm batches, each 96 queries, plus one warmup per method. Isolated JS Date.now wall-clock; unknown hardware. No production CPU, memory, cold-start or p95 result. Map setup 222 ms; landmark setup 154 ms. Timing checksums match deterministic counts.

| Method | Median batch ms / 96 queries |
|---|---:|
| classic | 279 |
| euclidean | 270 |
| learned_Intel Research Lab_lazy | 435 |
| learned_Intel Research Lab_gate | 268 |
| learned_MIT CSAIL_lazy | 437 |
| learned_MIT CSAIL_gate | 256 |

## Replay

From the C01 directory, acquire the pinned log as described in [Örebro pilot](OREBRO_EXTERNAL_PILOT.md).

```sh
node experiments/eval_orebro_query_gate.mjs /path/to/orebro.gfs.log results/plateau_pairwise_mlp_2026-12-12.json results/cheap_tertiary_baselines_2026-12-12.json results/orebro_external_pilot_2026-12-12.json
```

Add `--timing` for native high-resolution wall-clock and environment metadata. Standalone CLI not run in this session; DNS restricted. Fixed source and report Git blob identities are enforced. No inference of physical safety or positive learned efficacy.
