# C01 — Lossless adaptive landmark storage (2026-12-13)

Opt-in `landmarkStorage: 'adaptive'` keeps all landmark IDs, exact distances and unreachable sentinel -1. Per table, select signed Int8 for maximum reachable distance <=127, Int16 <=32767, otherwise Int32. No quantization or overflow. Existing default Int32 retained. BFS visits precisely the selected connected component, so checking the maximum over that component bounds every finite table entry. Conversion preserves all values; hence all heuristic, learned feature and progressive certificate operations receive identical inputs, and deterministic expansion/path order is preserved for identical query options and deterministic predictors. Scope: fixed undirected unit-cost grid. This is an engineering optimization, not a new general shortest-path theorem.

Storage is sum of table byteLength; not whole-process RSS, preprocessing peak, model bytes or queue memory. Conversion transiently holds Int32 and narrow tables. No end-to-end speed claim.

Executed isolated JavaScript comparisons: 82,944 synthetic calls over 512 masks and all endpoint pairs, 4 width boundaries, 576 comparisons on 192 previously exposed tasks on MIT third floor and Orebro, exact costs checked with existing independent map BFS for classic/Euclidean. Progressive learned ordering uses frozen existing weights, same terms and expansion traces. All 16 tables retained. MIT 3,026,816 -> 1,513,408 bytes; Orebro 3,970,560 -> 1,985,280 bytes. No new training, independent confirmation or physical trials. Sources and reconstruction as in PROGRESSIVE_ALT_2026-12-13.md and LEARNED_LANDMARK_SELECTION_2026-12-13.md; fetched mirror text length and reported blob IDs matched, native raw byte hashing pending.

Prior art: Goldenberg et al., The Compressed Differential Heuristic (2017), https://doi.org/10.3233/AIC-170743; Le & Ngo, AAC (2026 preprint), https://arxiv.org/abs/2604.20744. Lossless width selection is not learned compression or reproduction of either. Next compare against matched actual label bytes, including AAC, CDH, conventional selection and model bytes, and benchmark on independent sites.

Replay (native Node):
```sh
node tests/test_adaptive_storage.mjs
node experiments/eval_adaptive_storage.mjs /path/mit.log /path/orebro.log results/learned_landmark_selection_2026-12-13.json
C01_TIMING=1 node experiments/eval_adaptive_storage.mjs /path/mit.log /path/orebro.log results/learned_landmark_selection_2026-12-13.json
```
Timing mode is provided but not executed here; paired warm query timings exclude ordering and preprocessing and are not an end-to-end benchmark. Full CI remains pending.
