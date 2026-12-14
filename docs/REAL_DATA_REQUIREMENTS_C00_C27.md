# Real data for every DynNav track — C00–C27

The [machine-readable gate](../configs/contributions/real_data_gate.json)
includes all 28 IDs, source, retained report, executable workflow and remaining
scientific gap. Contract validation hashes each existing report; it does not
rerun all datasets or certify the underlying labels. The existing
[dataset programme](DATASET_EXECUTION_PROGRAM.md) remains authoritative for
C01–C27 historic replay. C00 uses recorded Dingo geometry with **synthetic**
future closure; no observed action-triggered hazard or physical return trial.
Do not equate any source with full end-to-end validation.

## New real-data experiments (pending)

- **C11:** COCO 2017 actual photographs and published object annotations.
  Fixed selection of 12 distinct validation images per six object categories;
  license IDs 4/5 only, no annotated person, exactly one candidate category
  present. Frozen CLIP checkpoint, no fitting on the subset. Compare top-1
  and top-3 to balanced random baselines, retain image IDs/license/source
  hashes and every prediction. [COCO terms](https://cocodataset.org/dataset/termsofuse.htm);
  [checkpoint](https://huggingface.co/openai/clip-vit-base-patch32/tree/8092f5b35a22023f7a822152e20837ac59cb91a3).
  This is visual recognition, not robot camera trajectory or metric goal
  grounding. Unknown pretraining overlap; annotations not exhaustive.
  The initial HTTPS hostname certificate check failed before inference. Revised acquisition uses full archives checked against independently published TensorFlow Datasets SHA-256 and exact sizes; no TLS verification is disabled. Individual image hashes are also retained.
  Do not retain or redistribute raw image bytes.
- **C27:** MR.CLAM Dataset 4 robot 3 for fitting and Dataset 9 robot 3
  (barrier session) for test. Public mirror pinned by Git blob and byte
  count, identity based on mirror README; official FTP equivalence and terms
  not independently verified. [Author dataset](https://asrl.utias.utoronto.ca/datasets/mrclam/).
  Fixed 10 s history, 30 s future observation, 40 s stride, 0.30 m radius;
  compare training prevalence, distance-only and motion-history logistic
  regression. Preserve no-positive test failure if it occurs; do not tune
  horizons after seeing outcomes. No observed revisit is not infeasibility.
  Same robot/site across different sessions; no action-triggered causal
  labels or proof of C27 theory.

## Acquisition and acceptance rules

For each contribution acquire the missing modality named by the gate before
promoting its evidence. Retain publisher URL, license/permissions, immutable
revision or checksum, sensor timestamps, exclusions, split identity, code
revision, dependency versions, raw prediction/label metrics and negative
outcomes. Independent test splits are at robot/session/site level where
possible. Source labels and modeled proxies must remain distinct. A CI pass
only means the scoped execution passed. No dataset substitutes for local
commissioning, physical hardware tests, human consent, or real causal
intervention labels. Raw third-party data are not committed.

[New workflow](../.github/workflows/real-data-coverage.yml) checks the complete
inventory and runs the two actual source acquisition experiments. Results
remain pending until independently inspected.

## First observed C27 execution

[Run 49392785737](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49392785737), [artifact 16808382974](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49392785737/artifacts/16808382974), ZIP SHA-256 independently verified `8ab9ae3981f116944c538b83359b54a3a07c4b607da0df446733ccb3dbdd3d10`. 87,676 and 125,925 original pose rows; 30 fit windows (one positive) and 25 test windows (four positive). Test Brier scores prevalence 0.150444, distance 0.155819, motion history 0.123523; ROC AUC 0.50, 0.714286 and 0.869048 respectively. Very sparse positive labels and same robot/site preclude a generalization or causal claim. C11 failed acquisition, not inference. New C11 acquisition remains pending.
