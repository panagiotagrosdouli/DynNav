# C01 — Neural fixed landmark selection under a memory budget (2026-12-13)

Exploratory follow-on to PR #344, not AAC reproduction. Train an 8-12-1 tanh MLP on 768 retained single-landmark log-expansion labels from Intel/MIT development maps, centered within query. 300 full-batch updates, deterministic seed 81231. Candidate generation is FPS-16. On each exposed target map sample 24 calibration queries whose endpoints exclude all test endpoints. Select one static subset per map by greedy max coverage of per-query normalized utilities. Compare FPS prefix, seeded random, classical gap utility, MLP-predicted negative log expansions, and actual single-landmark search utility (calibration only). All methods retain exactly 4 or 8 narrow tables; full16 is a larger-memory reference. The model and candidate tables are not needed at deployment; preprocessing memory is NOT matched. No selection from test labels. All maps already exposed and MIT institution overlaps. Synthetic tasks on recorded-derived maps, not physical robot motions.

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

The maximum of Manhattan and any fixed subset of exact ALT terms is admissible and consistent on the static undirected unit graph. Explicit landmarkCells builds only chosen tables and rejects duplicates and cells outside largest component. This is not a new ALT theorem. Prior art: AAC arXiv:2604.20744 (2026), https://github.com/anindex/aac ; CDH DOI 10.3233/AIC-170743 (2017). Neither reproduced here. No claim of novelty or superiority. Model fit MSE 0.22592831162952368 -> 0.19532745098014273. 2880 BFS/path checks (includes 768 calibration searches); 124416 synthetic equivalence checks. Native replay and full CI pending; source connector identities and lengths checked, native byte-hash replay pending. Source rights and map calibration remain unresolved. Do not redistribute raw bytes.

Replay: node experiments/eval_neural_memory_budget.mjs intel.json csail.json mit.log orebro.log results/learned_landmark_selection_2026-12-13.json ; node tests/test_explicit_landmarks.mjs. See prior source pins in LEARNED_LANDMARK_SELECTION_2026-12-13.md.
