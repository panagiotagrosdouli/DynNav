# C17 Agent 02 — geometry transfer state
Base 581b850a7a9006ddc683310bf9f8fdbe53d5251f; isolated branch ultimate/agent-02-topology-transfer.
Source: pinned Matterport simulator connectivity mirror; 90-scan inventory.
Historical six train and seven calibration buildings reused; 13 new C17
test buildings fixed at sorted inventory index 1 mod 7 before scoring.
Selection commit 10ec01ed; training frozen 04f43353; calibration frozen
239f72d9 before scoring. Two logistic models, equal building weights,
160 steps, LR .3, L2 .01; thresholds selected on calibration only.
All 26 source Git blobs/lengths recorded. No raw graphs redistributed;
original dataset terms and provenance require Agent 06 review.
Test: 1507 viewpoints, 134939 pairs, 3152 reference edges. Geometry
macro F1 .739083 vs historical radius .654792, distance logistic .653515;
macro AP .831637 vs .774686. Geometry macro Brier .0309444 vs .0403290.
Adverse: 635 false edges, 1065 missed edges, 1125 missing reachable pairs,
75 spurious reachable pairs, 24154 shorter-hop pairs, 92567 longer-hop
pairs. Hop distortion is not metric path cost or physical clearance.
No semantic, visual, physical or safety validation.
Actual V8 CPU: committed source reloaded; both trained models
(fit to six buildings), seven calibration buildings and 13
test buildings reproduced exactly; 440 assertions plus 110 label mutation
probability comparisons passed. Node CLI and node:test runner not yet run.
```bash
node contributions/17_topological_semantic_maps/experiments/eval_agent02_geometry_transfer.mjs /path/to/Matterport3DSimulator /tmp/c17.json
node --test contributions/17_topological_semantic_maps/experiments/test_agent02_geometry_transfer.mjs
```
Review pinned source manifest and three retained JSON receipts. Compare
cross-runtime numeric tolerances. Agents 06/07/03 review source terms,
independent replay/CI and graph integration. Agent 12 alone may merge.
No automatic merge or deployment. Lease released at handoff.
