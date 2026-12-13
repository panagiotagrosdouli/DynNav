# C01 — Attention pooling for joint landmark subset scoring (2026-12-13)

Exploratory extension of #346. New training labels are computed log(expansions/(optimal cost+1)) for whole subsets on two recorded-derived development maps (48 queries, 10 subsets per budget of 4 and 8). Input tokens include 8 existing local features, minimum and mean normalized geodesic separation within the subset, relative gap, and budget fraction. Compare uniform mean pooling and trainable single-head softmax pooling, each with a shared 12-unit tanh head; three seeds each, 240 epochs, ensemble mean. Attention pooling is not a full Transformer, no CNN executed. On each exposed target site and budget, 24 candidate subsets include prior calibration-selected sets and seeded random candidates. Select by predicted mean/attention, maximum start-target gap or actual calibration expansions (strong direct baseline), using identical 24 calibration queries disjoint in endpoints from 96 test queries. Retain only selected exact narrow tables at deployment. Match table bytes, not preprocessing cost or process RSS. All older baselines copied from pinned #346 report. New evaluation uses independent BFS and path checks.

## MIT third floor

| Method | Table bytes | Mean expansions |
|---|---:|---:|
| full16 | 1513408 | 205.10 |
| fps4 | 378352 | 632.29 |
| random4 | 378352 | 904.76 |
| gap4 | 378352 | 568.75 |
| neural4 | 378352 | 596.27 |
| search4 | 378352 | 584.53 |
| fps8 | 756704 | 379.22 |
| random8 | 756704 | 336.25 |
| gap8 | 756704 | 430.58 |
| neural8 | 756704 | 379.22 |
| search8 | 756704 | 311.97 |
| local4 | 378352 | 615.21 |
| euclidean4 | 378352 | 561.14 |
| geodesic4 | 378352 | 498.39 |
| local8 | 756704 | 389.81 |
| euclidean8 | 756704 | 369.52 |
| geodesic8 | 756704 | 416.96 |
| mean4 | 378352 | 568.75 |
| attention4 | 378352 | 568.75 |
| maxgap4 | 378352 | 568.75 |
| direct4 | 378352 | 390.02 |
| mean8 | 756704 | 379.22 |
| attention8 | 756704 | 379.22 |
| maxgap8 | 756704 | 430.58 |
| direct8 | 756704 | 311.97 |

## Orebro

| Method | Table bytes | Mean expansions |
|---|---:|---:|
| full16 | 1985280 | 159.81 |
| fps4 | 496320 | 320.63 |
| random4 | 496320 | 380.64 |
| gap4 | 496320 | 234.95 |
| neural4 | 496320 | 234.95 |
| search4 | 496320 | 234.95 |
| fps8 | 992640 | 193.13 |
| random8 | 992640 | 211.41 |
| gap8 | 992640 | 174.41 |
| neural8 | 992640 | 195.66 |
| search8 | 992640 | 170.05 |
| local4 | 496320 | 234.95 |
| euclidean4 | 496320 | 234.95 |
| geodesic4 | 496320 | 234.95 |
| local8 | 992640 | 195.66 |
| euclidean8 | 992640 | 195.17 |
| geodesic8 | 992640 | 196.41 |
| mean4 | 496320 | 234.95 |
| attention4 | 496320 | 234.95 |
| maxgap4 | 496320 | 234.95 |
| direct4 | 496320 | 234.95 |
| mean8 | 992640 | 174.41 |
| attention8 | 992640 | 174.41 |
| maxgap8 | 992640 | 174.41 |
| direct8 | 992640 | 170.05 |

Checks: {"train":960,"calibration":2304,"test":1536,"total":4800}. All source connector reported IDs and lengths checked; native byte-hash replay pending. Exposed maps, no independent site or new physical capture; no native timing, full CI, AAC reproduction, or novelty claim. No source raw bytes redistributed. Attention order/normalization regression: {"attentionPermutation":true,"attentionNormalization":true,"tokenPermutation":true}.

Replay: node experiments/eval_attention_subset_budget.mjs intel.json csail.json mit.log orebro.log results/learned_landmark_selection_2026-12-13.json results/graph_landmark_budget_2026-12-13.json ; self-test: node experiments/eval_attention_subset_budget.mjs --self-test.
