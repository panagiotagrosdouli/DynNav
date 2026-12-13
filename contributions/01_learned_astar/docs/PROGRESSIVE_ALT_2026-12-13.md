# C01 — exact progressive ALT and triangle certificates (2026-12-13)

Executed exploratory study. A partial maximum of consistent ALT terms is a lower bound on full ALT. Queue entries retain insertion serial; the Euclidean tertiary key is monotone in h. On pop, refine in chunks, reinsert if h increases; expand only after all terms evaluated or a certificate proves exact full h. Every live unrefined key is lexicographically <= its full key. A fully refined minimum entry is therefore also the minimum under the full key (including serial), so induction on expansions with identical relaxations proves the same expansion sequence and path as full ALT. For reachable landmark l, triangle inequality gives h_full <= d(u,t) <= d(l,u)+d(l,t). If the running lower bound equals that upper bound, remaining terms cannot increase it. At the goal h=0. Scope: fixed undirected unit grid, exact integer distances, Euclidean tertiary priority; not dynamic or physical safety.

Prior art: Lazy A* and rational selective heuristic computation are established by Tolpin et al. IJCAI 2013 (https://ijcai.org/proceedings/2013/106) and Karpas et al. AI 2018 (https://doi.org/10.1016/j.artint.2017.11.001); this is a scoped implementation/diagnostic, not invention of lazy A*. AAC 2026 https://arxiv.org/abs/2604.20744 is related landmark compression, not reproduced. Learned ordering uses frozen ridge model from previous study, no training or exact test distances used for order.

| Site | Method | Landmark terms | Term saving % | Heap pops | Requeues |
|---|---|---:|---:|---:|---:|
| MIT third floor | eager16 | 654048 | 0.00 | 20177 | 0 |
| MIT third floor | cert16 | 651760 | 0.35 | 20177 | 0 |
| MIT third floor | fixed4 | 437372 | 33.13 | 30729 | 10552 |
| MIT third floor | gap4 | 403420 | 38.32 | 20921 | 744 |
| MIT third floor | learned4 | 402636 | 38.44 | 20830 | 653 |
| MIT third floor | certGap4 | 401349 | 38.64 | 20921 | 744 |
| MIT third floor | certLearned4 | 400565 | 38.76 | 20830 | 653 |
| Orebro | eager16 | 561808 | 0.00 | 15522 | 0 |
| Orebro | cert16 | 557371 | 0.79 | 15522 | 0 |
| Orebro | fixed4 | 332964 | 40.73 | 18828 | 3306 |
| Orebro | gap4 | 326600 | 41.87 | 15931 | 409 |
| Orebro | learned4 | 326300 | 41.92 | 15820 | 298 |
| Orebro | certGap4 | 318442 | 43.32 | 15931 | 409 |
| Orebro | certLearned4 | 318329 | 43.34 | 15820 | 298 |

1344 cost/path/expansion checks on 192 already exposed recorded-map tasks, identical expansion traces among instrumented variants; independent BFS and legacy planner path/count checked. 165,888 synthetic progressive comparisons on all 512 binary 3x3 masks and all endpoint pairs, with full-ALT planner as reference. No new physical or independent-site evidence. Term count excludes order selection, certificate overhead and preprocessing; no speed or memory claim. All 16 tables retained. Native CLI/full CI not executed. Source blob IDs/lengths checked through connector; raw-source hash replay pending. Source rights and map calibration remain unresolved. Do not redistribute raw bytes.

Replay from C01 with pinned logs:

```sh
node experiments/eval_progressive_alt.mjs /path/mit.log /path/orebro.log results/learned_landmark_selection_2026-12-13.json
node tests/test_progressive_alt.mjs
```
