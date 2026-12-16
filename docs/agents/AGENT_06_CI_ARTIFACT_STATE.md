# Agent 06 — exact-head real-data artifact verification

Date: 2026-12-16. Main at start: `9955be8366c8f6cdd5c71d43ba4d04bc8a6f66d3`. Workflow source/PR #538 head: `2672d0ac6dce2c9a69933fb78b4e80754d94a861`. Runs 49760741727 (real data coverage), 49760741942 (dataset programme) completed successfully; documentation and research gap checks completed successfully, CI was queued when inspected. Main has advanced; PRs #519, #538, #560 reported nonmergeable at inspection. Agent 12 owns integration. No shared gate, parser, workflow or other agent source changes.

## Executed independent checks

Downloaded five actual exact-head artifact ZIPs via GitHub connector, matched all five published SHA-256 digests and ZIP CRC. Python 3.13.5, NumPy 2.3.5, scikit-learn 1.8.0. Local commands:

- `python audit.py /mnt/data > result.json` (run twice; cmp exit 0)
- `DYNNAV_ARTIFACT_ROOT=/mnt/data python -m unittest -v test_audit` (10/10 pass; seven injected failures rejected).

Use the committed audit.py and test_audit.py with directory containing the five ZIPs named `agent06-c11-real-photo.zip`, `agent06-c27-session.zip`, `agent06-c19-qwen.zip`, `agent06-c01-cross-site.zip`, `agent06-c18-c26-native.zip`. Exact artifact IDs/hashes and numerical receipt in `evidence/agent06/exact_head_ci_artifacts_2026-12-16.json`. No source archive redistributed. C01 and C18/C26 verified at archive-integrity level only, not independent metric replay.

## Scoped scientific conclusions

- C11: 72 unique actual labeled COCO photo prediction receipts; recomputed all ranks from six stored logits, class counts, confusion matrix, manifest/partial-output equality. 45/72 top1, 63/72 top3. Wilson intervals descriptive (fixed balanced sample, not probability sample of all indoor environments). Chair 3/12, television 1/12; 10/12 television images classified as dining table. COCO source image/annotation archive hashes, selected image IDs and license metadata reported by runner; raw images and actual weights not independently downloaded/rehashed here. Pretraining overlap unknown. No original C11 waypoint planner or metric goal validation.
- C27: protocol revision raw_gap_integrity_v2; recorded mirror source sessions 4 and 9, same robot 3. 34 candidate windows each; 3/9 excluded for gaps, 3/1 already home, retained 28/24; positives 1/4. Recomputed all labels from stored minimum distance, checked exclusion accounting and time spacing. Refit both frozen logistic pipelines on retained features; all 48 prediction probabilities match exactly. Brier motion history 0.1251039868, distance 0.1625715792, fit-prevalence 0.1560374150; AUC .85 vs .7125. Exploratory paired class-stratified case bootstrap (20,000, seed 20261216) Brier delta -0.03747, 95% [-0.12552, 0.07664], includes zero. Conditional on cases and fitted models, not session-level uncertainty. Only one positive training window; removing it leaves a single class. Earlier robot-held-out zero-positive report is a different experiment; do not overwrite or claim correction caused increased support. Raw trajectory and model-weights acquisition not independently repeated; no causal returnability or theorem claim.
- C19: 22 valid JSON objects, none has `waypoints`; 16 use singular `waypoint`, six `label`. Zero accepted/correct; lexical baseline 8/22. No alternate field accepted, no parser changes; Agent 02 owns schema-guided improvement and prospective new holdout. This is diagnostic only; not full raw instruction retrieval replay or independent model inference.

## Boundaries and next

No physical trials, no new local CLIP/Qwen inference, no independent source-level MR.CLAM reconstruction. Official MR.CLAM publisher publicly documents dataset, and the pinned mirror describes session identities; redistribution terms not established. Preserve all prior evidence and full-real-world gates. Next: Agent 02 C19 schema contract follow-up; Agent 08 scope wording; Agent 12 exact-head and merge conflict resolution. Review remaining C01/C18/C26 metrics separately. Existing hourly scheduled task unchanged; no new CI dispatch, purchase or deployment.
