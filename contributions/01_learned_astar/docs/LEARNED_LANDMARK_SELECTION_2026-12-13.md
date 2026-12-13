# C01 — learned query-specific landmark selection (2026-12-13)

Executed exploratory experiment. Instead of learning a tertiary priority, learn which precomputed ALT landmark bounds to evaluate. Select the subset once before search, without a query oracle. The maximum of Manhattan and any fixed subset of consistent landmark bounds remains consistent, and A* preserves exact cost. This is not a new general ALT theorem; query-adaptive landmark selection must be reviewed against prior work before claiming novelty. All 16 tables remain resident; no memory reduction or latency gain is established.

Training: Intel and MIT CSAIL recorded-derived maps, 24 generated queries/site; all 16 single-landmark searches per query; centered log expansions target, 8 features derived from landmark distances and geometry, standardized ridge linear model, 400 steps. 768 computed labels, not sensor samples. Training MSE 0.22457 → 0.19464. Test: same 96 MIT third-floor tasks and 96 Örebro tasks already exposed; no blind confirmation. MIT training/test institution overlaps. Raw source and map conventions/rights remain unresolved; no source redistribution.

| Site | Method | Mean expansions |
|---|---|---:|
| MIT third floor | full16 | 205.10 |
| MIT third floor | fixed4 | 632.29 |
| MIT third floor | gap4 | 246.72 |
| MIT third floor | learned4 | 244.44 |
| MIT third floor | fixed8 | 379.22 |
| MIT third floor | gap8 | 225.60 |
| MIT third floor | learned8 | 221.52 |
| Orebro | full16 | 159.81 |
| Orebro | fixed4 | 320.63 |
| Orebro | gap4 | 183.10 |
| Orebro | learned4 | 176.07 |
| Orebro | fixed8 | 193.13 |
| Orebro | gap8 | 174.46 |
| Orebro | learned8 | 173.27 |

2112 training/evaluation BFS and path checks passed. Same full16 Euclidean count as retained reports. Within-site 10,000 goal-cluster bootstrap comparisons against gap selection, exploratory and unadjusted. No native timing or physical claims. See full report and learned weights. Additional subset checks on all 512 synthetic 3x3 masks: 124,416 status/cost/path checks versus default planner; not an independent BFS oracle for the synthetic subset test (historical exhaustive BFS test is separate). 576 default-mode old/new comparisons on one rectangular fixture matched. Native CLI/full CI not executed here.

Replay from C01 with pinned source files (Git blob hashes verified by CLI):

```sh
node experiments/eval_learned_landmark_selection.mjs /path/intel.json /path/csail.json /path/mit.log /path/orebro.log results/mit_third_floor_2026-12-13.json results/orebro_external_pilot_2026-12-12.json
node tests/test_landmark_subsets.mjs
```

Source identities: YoloPopo/SLAM-Scan-Matching @ 5a09426d33afbf64db3a18c85d98af24d18ae11c DataSet/intel.json blob 3017aff0d227860e611cff1370e3d43d3d2488be (3738613 bytes); YoloPopo/SLAM-Scan-Matching @ 5a09426d33afbf64db3a18c85d98af24d18ae11c DataSet/csail.json blob 70e4652a40b1f28e9f2f221b98655bdeafefc587 (3293303 bytes); xiaofeng419/SLAM-2D-LIDAR-SCAN @ d469252f5b33e574bd239ad2625779497ac1d4cc DataSet/RawData/mit-csail-3rd-floor-2005-12-17-run4.log blob e6dc6aaceb44eaca7b628e59cfff9646ef15205b (8305404 bytes); Swepz/occupancy-grid-lidar @ aa660985d01f4ec3ebb9405a328950db4f3ad533 data/input/orebro.gfs.log blob 377161a5cec7cdb59786646d859eb4b49c02c2fa (291105 bytes). Connector-reported IDs and text lengths checked, native byte-hash replay pending. No new physical capture. All sites previously exposed. No superiority or publication-readiness claim.

## Direct 2026 prior art and novelty boundary

- Classical query-specific active landmarks predate this work: Goldberg, Kaplan and Werneck, Reach for A*: Shortest Path Algorithms with Preprocessing (2006), https://davidbader.net/publication/2006-mbbc/2006-mbbc.pdf#page=129 ; source-target bound ranking is a genuine classical baseline, not a DynNav invention.
- An T. Le and Vien Ngo, AAC: Admissible-by-Architecture Differentiable Landmark Compression for ALT, arXiv:2604.20744 (22 April 2026), https://arxiv.org/abs/2604.20744. AAC studies differentiable selection and matched-memory compression, including greedy comparators and road-network benchmarks. C01 currently retains all 16 tables and selects active bounds for each query using a ridge model fitted to single-landmark log expansion labels. It does not implement AAC or its matched-memory protocol. Their results are not directly comparable. Reproduce AAC and a greedy subset objective with matched graph, memory, query distribution and time accounting before making novelty or superiority claims. No numerical comparison to AAC executed.

## Additional executed regression

Re-ran the unchanged independent BFS exhaustive contract against the modified planner in isolated JS: 331776 calls, 82944 endpoint/budget cases, all passed. This is separate from the subset regression; native full CI remains required.
