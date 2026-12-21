# C02 · Sigma — Uncertainty Estimation and Calibration

[Ελληνικά](README_GR.md) · [Research portfolio](../README.md) · [Sigma platform](robot/README.md)

## Research at a glance

C02 investigates whether predictive intervals accurately represent localization error while remaining informative (sharp). Calibration is assessed separately from navigation execution.

| Evaluation | Reported evidence |
|---|---|
| MR.CLAM recorded-data evaluation | Conditional 95% pooled coverage: 95.17% at 1 s and 94.52% at 3 s |
| Gazebo uncertainty experiment | NLL increased from 1.076 to 1.196; two-sigma coverage decreased |
| Physical DynNav deployment | Not established by these experiments |

Pooled coverage is not a per-robot guarantee. The MR.CLAM results use shared recording provenance and an independent log-linear model; they do not validate the original neural model or sensor covariance.

[Mathematical formulation](#4-mathematical-formulation) · [Experiments](#8-experiments-and-results) · [Reproduction](#11-reproduction-and-code-map)


## Authentic recorded-data and ROS 2 evidence

- **Recorded source:** [MR.CLAM + LILocBench/Dingo](https://asrl.utias.utoronto.ca/datasets/mrclam/).
- **Evaluation:** Recorded pose/odometry; fit and evaluate calibration; coverage, NLL, sharpness.
- **Retained evidence:** [report](../../evidence/c02_real_dingo_intervals_2026-12-10.json) · [replay workflow](../../.github/workflows/c02-pytorch-real-replay.yml).
- **Open scientific gate:** Clock/extrinsic alignment and independent covariance labels; simulator calibration worsened.
- **Boundary:** Recorded-data replay and generated Gazebo observations are separate; neither is a new physical DynNav trial.

<!-- dynnav-research-video:start -->
### Dedicated ROS 2 / Gazebo recording

![C02 original simulation excerpt](robot/research_video.gif)

[Full MP4, metadata and experiment artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49654238684/artifacts/16933847725) · [Video provenance](robot/research_video.json)

Scope: scoped experiment; exit 0 (execution only). Original simulation footage, not a physical robot or proof of efficacy.
<!-- dynnav-research-video:end -->


## Three-way calibration on recorded physical-robot data

New executed [MR.CLAM evidence](MRCLAM_THREE_WAY_UNCERTAINTY_EVIDENCE.md): 7,351 one-second and 2,428 three-second held-out windows, five cyclic three-train/one-calibration/one-test robot folds. Calibrated conditional 95% pooled coverage 95.17% / 94.52%, mean radii 0.03890 / 0.12971 m. Fixed calibrated coverage 94.72% / 94.15%, radii 0.06727 / 0.19798 m. Some individual robots fall below nominal coverage; horizons/folds share the recording. Independent log-linear model, not original PyTorch or validated sensor covariance.

## Recorded Gazebo motion · C02

![C02 Gazebo](robot/rendered.gif)

### What was implemented and measured — Sigma

| Stage | Evidence |
|---|---|
| Method | Fit a wheel-yaw scale on earlier recorded odometry/IMU and apply the uncertainty-related speed control to the subsequent route. |
| Execution and result | 4 waypoints; terminal error 0.0661 m; 158 updates. Gaussian NLL worsened 1.076→1.196; two-sigma coverage 3.09%→2.98%. |
| Limitations | The assumed uncertainty model is inadequate; independent calibration is needed. |

**Files:** [execution code](../../scripts/research_missions/feedback.py) · [measured report](../../robots/nine_run_49313398996.json) · [run 49313398996](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49313398996) · [SDF](robot/model.sdf) · [assets](assets/) · [code](code/) · [docs](docs/) · [experiments](experiments/) · [models](models/) · [results](results/) · [tests](tests/).

**Data and reproduction:** [c02_mrclam_cross_robot_coverage_2026-12-10.json](../../evidence/c02_mrclam_cross_robot_coverage_2026-12-10.json) · [c02_real_dingo_intervals_2026-12-10.json](../../evidence/c02_real_dingo_intervals_2026-12-10.json). [Run the fleet](../../robots/README.md#run-one-or-more-robots) · [verify the recordings](../../scripts/rendered_fleet/extract_verified.py). The GIF contains five original frames from motion commissioning, not a video of the separate algorithm-specific mission. Full validation remains open.


Independent verification of all 5 original frames, SHA-256 digests and MCAP messages: [fleet verification report](../../robots/rendered_verification_49300308130.json). Rendering evidence does not certify a complete research mission or physical robot.

Five observed camera frames. Motion commissioning recorded scan × 28. The shared batch MCAP contains 4015 messages. This simulation checks motion and sensors only.

[Frame](robot/rendered.png) · [Trajectory](robot/rendered.csv) · [Metadata](robot/rendered.json) · [ROS bag](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49300308130/artifacts/16759591702)

## Sigma — dedicated C02 research robot

![Sigma robot design and intended function](robot/overview.svg)

**Intended mission:** Calibrate localization uncertainty. Sensors: imu, lidar. Dedicated Gazebo model and ROS 2 topics `/model/c02/...`.

[Robot architecture, operation and limits](robot/README.md) · [SDF](robot/model.sdf) · [ROS 2/Gazebo runs and trajectory artifacts](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/research-robot-fleet.yml).

The image is a design schematic. Initial commissioning measures simulator motion and messages, not validation of the intended mission or a physical robot.

### Measured ROS 2 / Gazebo execution — 2026-12-14

![Measured Sigma trajectory and speed](robot/measured_commissioning.svg)

**PASS — motion commissioning:** displacement 0.512 m, 101 world pose samples, 101 wheel odometry messages and 108 IMU messages. This is executed simulation, not physical robot data. The motion check does not establish contribution mission efficacy.

[Measured JSON](robot/measured_commissioning.json) · [Raw run artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965/artifacts/16753839005)



## 2026-12-14 — C02 closure continuation (software controls, not certification)

The full native workflow at PR #376, run [49161505302](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49161505302), returned failure with job 151231251416, no recorded steps, and its log endpoint returned 404 BlobNotFound. This is not a recorded numerical test failure. Local DNS for github.com, api.github.com and raw.githubusercontent.com was unavailable. No native raw-source training or native external replay ran in this work session.

- C02.1: [official archive audit](experiments/audit_mrclam_official.py) accepts original ZIPs supplied by a researcher, checks 30 pinned mirror member identities by byte size and Git blob SHA-1, records archive/member SHA-256, rejects missing/ambiguous/mismatching files and never extracts or redistributes raw observations. Five fixture tests passed locally. The [official MR.CLAM documentation](https://asrl.utias.utoronto.ca/datasets/mrclam/) identifies logged linear/angular commands, Vicon reference poses (100 Hz) and NTP synchronization (reported mean error about 1 ms). This is source documentation, not verification of the bytes or clocks in the retained mirrors. The official page requests citation of Leung et al. (2011, DOI 10.1177/0278364911398404); explicit redistribution rights remain unverified.
- C02.7: the full training checkpoint now also retains the training-only log-linear normalizer and regression coefficients. No model selection or training settings changed.
- C02.8: [native external evaluator](experiments/eval_mrclam_native_external.py) evaluates the same robot-ID Dataset1 fold on Dataset2/3 using checkpoint hashes, frozen normalizers, fixed MC dropout seed rule (training seed + 2000, 32 passes over each robot/horizon batch), unchanged Dataset1 calibration quantiles and no fitting on holdout errors. All four methods, two calibration policies, three nominal coverage levels, both horizons and all five robots per session are retained, including negative outcomes. Existing Node external replay is invoked to check classical delayed-policy parity. This is a new exploratory extension of the existing frozen protocol: the sessions have already been used for classical analysis; they are not untouched independent confirmation for publication. Batch MC dropout is not streaming inference.
- C02.10: external scoring time and process resource use are captured by the updated workflow; this is not ROS2, A* or hardware end-to-end latency. The workflow retains trained checkpoints and aggregate results, with no raw input upload.
- Local software controls: 8 native frozen-prediction tests + 5 archive fixture tests passed on Python 3.13.5, PyTorch 2.10.0+cpu, NumPy 2.3.5. Git blob identities of both implementations and both test files matched local tested bytes. No external-data outcomes or new real performance numbers are claimed.

Reproduction after acquiring the official ZIP files (keep raw inputs private):

```bash
E=contributions/02_uncertainty_calibration/experiments
python "$E/test_audit_mrclam_official.py"
python "$E/test_native_external.py"
python "$E/audit_mrclam_official.py" --dataset1 /path/to/official1.zip --dataset2 /path/to/official2.zip --dataset3 /path/to/official3.zip --out /tmp/official_audit.json
python "$E/eval_mrclam_neural_robust_full.py" --data-root /path/to/pinned/dataset1 --out /tmp/c02-full --download
python "$E/eval_mrclam_native_external.py" --run /tmp/c02-full --data-root /path/to/pinned/external --out /tmp/c02-external --download
```

All prior acceptance gates remain in force. C02.1 official bytes/terms, C02.2–C02.6 independent confirmation and dependence/label-clock assumptions, C02.7–C02.8 actual native execution and independent sites, C02.9 paired map/trajectory and verified ROS2 fallback, and C02.10 deployed timing remain open. No stage is certified by this change or by a merge.


**Author:** Panagiota Grosdouli  
**Research programme:** DynNav — Integrated Research Framework for Autonomous, Adaptive, Risk-Aware and Recoverability-Aware Robotics  
**Living research dossier · Evidence snapshot: 13 December 2026**

[Ελληνικά (historical summary)](README_GR.md) · [C01 dossier](../01_learned_astar/README.md) · [Historical C02 README](https://github.com/panagiotagrosdouli/DynNav/blob/dd1822465edd0d3f0940d5527b82e4c4b3993c02/contributions/02_uncertainty_calibration/README.md)

> **Research status:** exploratory offline calibration on recorded observations and historical generated-data software controls. No general 95% coverage guarantee, independent untouched-session confirmation, calibrated live pose covariance, physical safety or current green CI claim. The selective policy has a deterministic radius cap, not a safety certificate. C02.6 establishes explicit assumption-dependent mathematical contracts, not verified coverage of the current replays.

## 1. Executive summary

C02 asks whether uncertainty estimates reliably describe forecast error and can be passed to risk-aware planners. The programme progresses from uncertainty/error diagnostics to disjoint calibration, real recorded Dingo and MR.CLAM replays, learned heteroscedastic scales, robust robot-group calibration, delayed cross-session adaptation and selective prediction. The central result is that pooled coverage can conceal individual robot failures, cross-session shifts can invalidate frozen calibration, and restoring coverage can produce unusably broad radii. Selective prediction limits radius by abstaining, but does not restore nominal coverage on all evaluated sessions.

**Ελληνική περίληψη:** Η C02 εξετάζει την αξιοπιστία της αβεβαιότητας στη ρομποτική πλοήγηση. Τα πραγματικά καταγεγραμμένα δεδομένα δείχνουν ότι η καλή συνολική κάλυψη δεν συνεπάγεται καλή κάλυψη ανά ρομπότ ή συνεδρία. Η προσαρμοστική βαθμονόμηση βελτιώνει την κάλυψη αλλά μπορεί να αυξήσει υπερβολικά την ακτίνα. Η επιλεκτική μέθοδος περιορίζει την ακτίνα με αποχή από προβλέψεις, χωρίς να εξασφαλίζει κάλυψη 95%. Το README είναι ενιαίο ερευνητικό αρχείο, όχι δήλωση πλήρους ολοκλήρωσης.

| Retained finding | Scope |
|---|---|
| Dingo 95% nominal coverage 39.77%, RMSE 0.535 m | Recorded residual diagnostic; alignment and clocks unresolved |
| Dataset1 learned three-way calibration 95.17% / 94.52% | 1/3 s pooled coverage; worst robot 91.97% / 90.24% |
| Dataset1 robust learned max-group 95.93% / 96.21% | Different matched 2/2/1 folds and timestamp eligibility; worst robot 93.93% / 92.98% |
| Dataset9 frozen learned robust 7.82% / 7.55% | Severe failure on incompletely verified mirror |
| Dataset9 rolling adaptation 91.48% / 90.30% | 5 s feedback; mean radius 50.71 / 207.65 cm |
| Dataset9 selective coverage 94.05% / 84.35% | Conditional on 79.70% / 31.00% acceptance |
| Physical trials | No verified new own physical uncertainty-control trials |

## 2. Contents

- [Research questions](#3-research-questions-and-scope)
- [Mathematical formulation](#4-mathematical-formulation)
- [Architecture](#5-algorithmic-architecture)
- [Real data and provenance](#6-real-data-and-provenance)
- [Chronology](#7-research-chronology-and-integration)
- [Results](#8-experiments-and-results)
- [Learning and ablations](#9-learning-models-and-ablation-design)
- [Correctness and statistics](#10-statistical-analysis-and-correctness)
- [Reproduction](#11-reproduction-and-code-map)
- [ROS 2 and planner integration](#12-ros-2-and-physical-robotics)
- [Literature](#13-literature-and-novelty-boundary)
- [Roadmap](#14-roadmap-and-publication-gates)
- [Documentation policy](#15-living-documentation-policy)
- [Earlier evidence](#16-retained-earlier-evidence)

## 3. Research questions and scope

| ID | Question | Current answer |
|---|---|---|
| RQ1 | Does predicted uncertainty track error? | Sometimes; ranking, calibration and accuracy are distinct. |
| RQ2 | Does calibration generalize across disjoint groups? | Pooled performance improves in some conditions; worst groups can fail. |
| RQ3 | Does learned scale improve sharpness? | At nominal 95% on Dataset1, yes descriptively; not uniformly at 99%. |
| RQ4 | Does maximum-group calibration improve robustness? | Pooled coverage improves relative to learned pooled calibration; no unseen-group guarantee. |
| RQ5 | Does frozen calibration transfer across sessions? | Severe failure on mirror Dataset9; source quality confounds attribution. |
| RQ6 | Can delayed adaptation recover coverage? | Partially, at substantial radius cost. |
| RQ7 | Can abstention prevent excessively broad issued predictions? | Yes by construction; coverage and availability remain tradeoffs. |
| RQ8 | Can causal data-quality gates distinguish source problems from shift? | Dense gate detects cadence difference but rejects all Dataset9; matched thinning does not reproduce its collapse. Attribution remains open. |
| RQ9 | Can native uncertainty learning generalize to independent sessions? | Open; existing real-data PyTorch evaluation code is not sufficient evidence. |
| RQ10 | Can calibrated uncertainty safely influence C03 and physical control? | Open; explicit fallback, runtime and physical validation required. |

The primary MR.CLAM contract is offline planar constant-twist forecasting from a known initial reference pose and a recorded velocity command. It is not live localization, full pose covariance, collision probability or safe return.

## 4. Mathematical formulation

### 4.1 Forecast and residual

For initial planar pose (x,y,theta), command (v,w) and nominal horizon h, the constant-twist displacement for nonzero w is:

```text
dx = (v/w) * [sin(theta+w*h)-sin(theta)]
dy = (v/w) * [cos(theta)-cos(theta+w*h)]
e = || p_reference(endpoint) - (p_initial + [dx,dy]) ||_2
```

For near-zero w the straight-line limit is used. The residual is a radial distance in meters, not an axiswise Gaussian confidence interval.

### 4.2 Learned scale and calibration

The log-linear baseline uses features |v|, |w| and |v*w|, standardized on training data with bounded inputs and exponent. Let sigma(x)>0 be the fitted radial scale; calibration scores are s_i=e_i/sigma(x_i). For nominal coverage q and n calibration scores, use order statistic k=ceil((n+1)*q), when finite and available.

```text
r(x) = Q_k(scores) * sigma(x)
q_group = max_g Q_k(scores_g)
```

At the same fitted scale, maximum group quantile cannot be less than the pooled quantile when finite. This does not imply conditional coverage for new robots or sessions. A split-conformal marginal coverage theorem requires appropriate exchangeability and quantile conventions; these conditions are not established for the dependent replays.

### 4.2a C02.6 — finite-sample coverage contract and proof

**Proposition 1 (split-conformal radial coverage).** Fix a trained predictor and strictly positive finite scale using data disjoint from calibration/test. Conditional on the training information, assume the n calibration scores and one test score are jointly exchangeable, computed with the same frozen score definition and sampling/eligibility protocol. Let q=1-alpha, k=ceil((n+1)*q), and Q be the kth smallest calibration score, with Q=+infinity when k=n+1. Issue the *uncapped*, unselected ball of radius Q*sigma(x). Then P(test error <= radius | training information) >= q. This is marginal over calibration and test, not conditional on the realized calibration sample or individual covariates.

Proof: break ties by independent continuous random tie-breakers. The test rank among n+1 scores is uniform on 1,...,n+1 by exchangeability. A rank <= k implies the unrandomized test score is no greater than Q. Its probability is k/(n+1)>=q; with distinct scores the rank bound is exact. For k=n+1 the infinite ball covers every finite score. The minimum n for a finite order statistic at 90/95/99% is 9/19/99 respectively. The current replay's frozen fallback when history is insufficient is **not** this infinite-quantile convention and receives no theorem from it.

**Proposition 2 (fixed groups).** For prespecified groups with exchangeable calibration and test scores within each group (conditional on training, group membership and calibration group count), a group-specific conformal threshold has the preceding marginal guarantee within that group. The maximum over group thresholds preserves it by set inclusion for represented groups satisfying the assumptions. At the same scale, the maximum group threshold also dominates the pooled threshold deterministically: if all thresholds are finite, at least sum_g ceil((n_g+1)*q) pooled scores are <= the maximum, and this sum is >= ceil((sum_g n_g+1)*q). If any threshold is infinite, domination is immediate. No claim follows for unseen groups, dependent calibration windows, or data-selected groups without additional justification.

**Proposition 3 (selective risk bound).** Let C be the coverage event of a valid unselected predictor, A its issuance event, and p=P(A)>0. If issuance retains the same prediction set (rather than clipping or replacing it), P(C^c | A)=P(C^c intersect A)/p <= min(1,alpha/p). Hence a sufficient design target for conditional miss rate delta is a prespecified proven acceptance lower bound a>0 and unselected miscoverage alpha<=a*delta. Observed acceptance on a reused session is not such a population bound. A fixed quality stratum can instead be calibrated separately using Proposition 2 if eligibility is observable before prediction and exchangeability holds within that stratum. A gate chosen after calibration or dynamic selection among multiple models is not covered automatically. If M candidate predictors each have valid marginal error budgets alpha_m and the selected set equals one of them, a union bound gives issued miss probability <= sum_m alpha_m (and conditional miss <= min(1,sum_m alpha_m/p)); no independence is needed, but each candidate guarantee is essential. The current rolling/frozen/fixed policy has not established those assumptions.

**Counterexample.** Randomly permute 20 paired feature/score observations: 19 have score 0 and gate=false, one has score 1 and gate=true; hold out one observation uniformly, calibrate on the other 19 at 95%. Unselected coverage is exactly 19/20, but the feature-only gate issues only for the high-score observation, where radius is 0 for unit scale and coverage is 0/1. Even a causal fixed gate and a radius cap cannot establish nominal conditional coverage. With zero issuance, conditional coverage is undefined. Separately, 32 past zero scores yield a zero rolling quantile before a positive next score; arbitrary shifts are not controlled by the rank theorem.

**Proposed session-level alternative (not implemented on MR.CLAM).** Freeze forecast, scale, horizon set, eligibility and score aggregation in advance. Use one maximum normalized error per independently exchangeable session, computed across all prespecified eligible windows (and horizons, if desired); apply Proposition 1 across session maxima. Then the next exchangeable session has simultaneous coverage of its eligible windows with marginal probability >=q, provided its same maximum is well-defined. At 95%, at least 19 calibration sessions are needed for a finite threshold, not 19 windows from one session. Session exchangeability, comparable eligibility, missing labels and protocol equivalence must be verified; the existing Dataset1/4/9 evidence does not meet this contract. A finite radius cap can still force abstention; safety, all-time availability and coverage conditional on issuance are distinct.

### 4.3 Delayed adaptation

The frozen Dataset1 model, normalization and initial quantiles are retained. The rolling policy updates with the latest at most 128 normalized scores whose endpoint time plus feedback delay is no later than decision time. Before 32 available scores or if the order statistic is unavailable, the frozen robust multiplier is used.

### 4.4 Selective shift-aware calibration

Maintain shadow predictions for frozen learned robust, rolling learned adaptive and fixed robust, including windows where the selective policy abstains. For each model estimate the last-32 available miss fraction:

```text
miss_m(t) = (1/32) * sum_i 1[e_i > r_m(i)]
eligible_m = (miss_m(t) <= 0.10) AND (r_m(t) <= R_max)
```

After 32 available outcomes, choose the first eligible policy in the order frozen, adaptive, fixed; otherwise abstain (including cold start). The code checks finite, nonnegative selected radii. With 32 observations the 10% threshold permits at most three misses. The deterministic contract is:

```text
issued(t) => 0 <= r(t) <= R_max
acceptance = issued / evaluable_windows
conditional_coverage = covered_issued / issued   (undefined if issued=0)
covered_fraction_all = covered_issued / evaluable_windows
                     = acceptance * conditional_coverage
```

The contract does not establish 95% conditional or marginal coverage, safe clearance, or statistical shift detection. The monitor assumes delayed reference feedback even for abstentions. Retrospective window eligibility uses reference endpoints and the initial pose is oracle-provided; future-residual mutation checks alone do not prove live pipeline causality.

## 5. Algorithmic architecture

```mermaid
flowchart TD
 A[Recorded reference and commands] --> B[Source identity and timestamp audit]
 B --> C[Offline constant twist forecasts]
 C --> D[Training only scale fitting]
 D --> E[Independent calibration robot groups]
 E --> F[Frozen fixed and learned radii]
 F --> G[Delayed rolling scores and shadow miss monitor]
 G --> H{Radius and reliability gates}
 H -->|Pass| I[Issue bounded radius]
 H -->|Fail| J[Abstain]
 I --> K[Offline coverage and sharpness audit]
 J --> K
 K --> L[Proposed C03 interface and fallback validation]
```

This diagram summarizes the recorded-data research and proposed interface. An exploratory command-quality gate is now evaluated offline (section 8.6); operational source validation and tested physical fallback remain open.

## 6. Real data and provenance

| Source | Scope | Retained evidence |
|---|---|---|
| Dingo recorded trajectory | 2,328 matched pairs; 699 held out; chronological 40/30/30 split | [PR #284](https://github.com/panagiotagrosdouli/DynNav/pull/284), [JSON](../../evidence/c02_real_dingo_intervals_2026-12-10.json) |
| MR.CLAM Dataset1 mirror | 5 robots; 435,114 reference and 490,805 command rows; 925,919 total | [Pinned mirror](https://github.com/1988kramer/UTIAS-practice/tree/ed9ec8192b803c90aa0335b6c77850f17e5e8f4c/MRCLAM_Dataset1) |
| Mirror labeled Dataset4 Robot3 | 87,676 reference + 95,818 odometry rows | [Cross-session diagnostics](results/mrclam_cross_session_source_diagnostics.json) |
| Mirror labeled Dataset9 Robot3 | 125,925 reference + 11,524 odometry rows | [Pinned third-party mirror](https://github.com/ChengeYang/Probabilistic-Robotics-Algorithms/tree/b597045a9dd86bbb93799607691d7cc3f4e7d8b8) |

Dataset4/9 mirror total: 320,943 source rows. Git blob IDs and full lengths matched recorded manifests. Official dataset: [UTIAS MR.CLAM](https://asrl.utias.utoronto.ca/datasets/mrclam/), [DOI](https://doi.org/10.1177/0278364911398404). Mirror Dataset9 spans about 1,387 s versus official nominal 2,100 s, with median command cadence 120 ms versus 10 ms in Dataset4 and reference gaps up to 7.53 s. The mirror labels, archive equality, reuse terms and physical robot identity remain unverified independently. The source odometry values are velocity commands, not measured true velocity. Raw data are not redistributed. Counts from repeated replays must not be added as independent observations.

## 7. Research chronology and integration

| Stage | Evidence / PR | Status at documentation snapshot |
|---|---|---|
| Original scalar uncertainty diagnostics | Historical README and baseline | Generated-data controls |
| Disjoint map calibration, training-only normalization, ROS 2 DDS | [#220](https://github.com/panagiotagrosdouli/DynNav/pull/220), [deep report](DEEP_VALIDATION_REPORT.md) | Historical executed CI on generated archive |
| Dingo residual calibration | [#284](https://github.com/panagiotagrosdouli/DynNav/pull/284) | Merged; offline recorded diagnostic |
| Ordered robot-pair MR.CLAM audit | [#310](https://github.com/panagiotagrosdouli/DynNav/pull/310) | Merged; executed offline |
| Three-way MR.CLAM calibration and replay | [#328](https://github.com/panagiotagrosdouli/DynNav/pull/328) | Merged; 770 exact numerical comparisons in separate JS execution |
| Existing PyTorch drift network real replay | [#329](https://github.com/panagiotagrosdouli/DynNav/pull/329) | Merged code; PR explicitly reports real training/replay not executed |
| Robot-stratified audit and robust group ablation | [#368](https://github.com/panagiotagrosdouli/DynNav/pull/368) | Merged; actual offline replay, no green CI claim |
| Frozen cross-session adaptation and selective policy | [#369](https://github.com/panagiotagrosdouli/DynNav/pull/369) | Merged; actual offline replay reported, CI unresolved |
| Causal command-quality gates and cadence sensitivity | [#370](https://github.com/panagiotagrosdouli/DynNav/pull/370), [C02.5 results](results/mrclam_data_quality_2026-12-13.json) | Merged; executed exploratory mirror replay; official source verification open |
| C02.6 mathematical coverage contract | [#371](https://github.com/panagiotagrosdouli/DynNav/pull/371), [Proofs](#42a-c026--finite-sample-coverage-contract-and-proof), [exact audit](results/coverage_contract_2026-12-13.json) | Merged; conditional mathematical results and combinatorial controls; all eight PR workflows failed; application assumptions remain unverified |
| C02.7 native neural pilot | [#372](https://github.com/panagiotagrosdouli/DynNav/pull/372), [Results](results/mrclam_neural_pilot_2026-12-13.json) | Merged; five native CPU folds, derived real-data subset; all eight PR workflows failed |
| C02.7 two-horizon extension | [Results](results/mrclam_neural_two_horizons_2026-12-13.json) | Ten native CPU folds, matched log-linear comparison; full replay pending |

Merge status is not equivalent to scientific validation. The preceding C01 checkpoint is [#367](https://github.com/panagiotagrosdouli/DynNav/pull/367); C02 is a separate contribution.

## 8. Experiments and results

### 8.1 Historical generated data and Dingo

Original generated grid evaluation: 25,235 states, 30 tasks, MAE 0.8986, Pearson -0.0504, Spearman 0.4040, ECE-style 3.0011. Empirical 1/2/3 sigma coverage 86.84/88.73/89.53%; these are scalar historical benchmark quantities, not localization meters. In 10 disjoint map splits nominal 90% mean coverage was 91.410% raw-standardized versus 91.417% after global scaling, with equal mean half-width 15.603 units; global positive scaling cancels under re-estimated score quantiles. Minimum seed coverage 88.651%. Dingo nominal 95% empirical 39.77%, RMSE 0.535 m; candidate XY alignment and unvalidated clocks/extrinsics limit interpretation.

### 8.2 Dataset1 three-way calibration

Five cyclic 3-train/1-calibration/1-test robot splits, same recording. Mean radius in cm at nominal 95%:

| Horizon | Windows | Fixed pooled coverage | Learned pooled coverage | Learned worst robot | Fixed / learned mean radius |
|---|---:|---:|---:|---:|---:|
| 1 s | 7,351 | 94.72% | 95.17% | 91.97% | 6.727 / 3.890 |
| 3 s | 2,428 | 94.15% | 94.52% | 90.24% | 19.798 / 12.971 |

Two of five learned test robots below nominal at both horizons. At 99%, learned average radius can exceed fixed. [Protocol](MRCLAM_THREE_WAY_UNCERTAINTY_EVIDENCE.md) · [Replay verification](MRCLAM_REPLAY_VERIFICATION_2026-12-10.md) · [Robot audit](ROBOT_COVERAGE_AUDIT_2026-12-13.md).

### 8.3 Dataset1 robust group ablation

Five cyclic 2-train/2-calibration/1-test robot folds per horizon; timestamp rule differs from section 8.2. Matched 2x2 comparison at nominal 95%:

| Horizon | Policy | Pooled | Worst robot | Mean radius cm |
|---|---|---:|---:|---:|
| 1 s | Fixed pooled | 94.92% | 93.32% | 6.744 |
| 1 s | Fixed max group | 95.80% | 94.49% | 6.809 |
| 1 s | Learned pooled | 94.94% | 93.37% | 3.913 |
| 1 s | Learned max group | 95.93% | 93.93% | 3.960 |
| 3 s | Fixed pooled | 94.89% | 91.10% | 19.909 |
| 3 s | Fixed max group | 95.43% | 91.93% | 20.085 |
| 3 s | Learned pooled | 94.97% | 92.77% | 12.654 |
| 3 s | Learned max group | 96.21% | 92.98% | 14.127 |

7,349 and 2,427 windows; 10 fitted folds, 24 aggregate and 120 fold/level/method cells. Max-group learned radii are smaller than max-group fixed at 95%, but not uniformly at 99%. [Evidence](MRCLAM_ROBUST_GROUP_EVIDENCE_2026-12-13.md) · [Results](results/mrclam_robust_group_2026-12-13.json).

### 8.4 Cross-session delayed-feedback calibration

Frozen Dataset1 train robots 1/2, calibration robots 4/5, test robot 3 fold per horizon. 3,347 evaluable horizon-window observations, 60 aggregate conditions and 50,205 method/level/window evaluations, not independent samples. At nominal 95%:

| Mirror / horizon | Windows | Fixed robust | Learned robust | Adaptive 5 s | Adaptive 30 s | Adaptive 5 s mean / P95 radius cm |
|---|---:|---:|---:|---:|---:|---:|
| Dataset4 / 1 s | 1,376 | 97.67% | 97.24% | 95.20% | 94.69% | 2.86 / 8.27 |
| Dataset4 / 3 s | 462 | 96.75% | 96.75% | 96.32% | 96.32% | 11.43 / 28.66 |
| Dataset9 / 1 s | 1,138 | 89.02% | 7.82% | 91.48% | 87.26% | 50.71 / 317.81 |
| Dataset9 / 3 s | 371 | 66.58% | 7.55% | 90.30% | 87.33% | 207.65 / 978.00 |

Dataset9 frozen learned robust fails even relative to fixed robust. Adaptation is insufficient at 95% and radii can be enormous. 24/24 tested future-residual mutation checks passed in reported isolated execution. [All 60 conditions and protocol](MRCLAM_CROSS_SESSION_ADAPTIVE_EVIDENCE_2026-12-13.md) · [JSON](results/mrclam_cross_session_adaptive_2026-12-13.json).

### 8.5 Selective shift-aware calibration

Same four mirror files and 3,347 evaluable windows; not new independent evidence. 16 conditions, 32/32 reported future-residual mutation checks. Nominal 95%, feedback delay 5 s:

| Mirror / horizon | Cap m | Adaptive coverage (all) | Selective acceptance | Selective coverage (issued) | Covered / all | Issued mean radius cm |
|---|---:|---:|---:|---:|---:|---:|
| Dataset4 / 1 s | 0.25 | 95.20% | 97.31% | 97.16% | 94.55% | 3.02 |
| Dataset4 / 3 s | 0.75 | 96.32% | 92.64% | 96.96% | 89.83% | 12.91 |
| Dataset9 / 1 s | 0.25 | 91.48% | 79.70% | 94.05% | 74.96% | 5.82 |
| Dataset9 / 1 s | 0.50 | 91.48% | 85.68% | 94.05% | 80.58% | 10.36 |
| Dataset9 / 3 s | 0.75 | 90.30% | 31.00% | 84.35% | 26.15% | 18.29 |
| Dataset9 / 3 s | 1.50 | 90.30% | 58.49% | 91.24% | 53.37% | 46.77 |

At strict caps Dataset9 issued/covered/abstained counts are 907/853/231 (1 s), 115/97/256 (3 s). With 30 s and 0.75 m at 3 s, conditional coverage drops to 76.70% and acceptance to 27.76%. Radius reduction is partly mechanical because large predictions are rejected; compare matched accepted subsets for sharpness claims. First alarm elapsed times from first evaluable window are not known shift-onset detection delays. No setting achieves nominal 95% conditional coverage in Dataset9 at 5 s. [Full evidence](MRCLAM_SELECTIVE_SHIFT_EVIDENCE_2026-12-13.md) · [JSON](results/mrclam_selective_shift_2026-12-13.json).

### 8.6 Causal command-quality gating and controlled cadence sensitivity (C02.5)

Fresh re-fetch of all four pinned mirror blobs, 320,943 source rows, 3,347 prior-matched evaluable horizon-window observations. The new gate uses only the most recent command at or before decision time and the trailing 32 timestamp gaps (33 commands required). It computes command age, median gap and maximum gap. Two exploratory fixed profiles:

| Profile | Maximum age | Maximum median gap | Maximum single gap |
|---|---:|---:|---:|
| Dense | 50 ms | 25 ms | 150 ms |
| Sparse-tolerant | 100 ms | 150 ms | 350 ms |

A gate failure suppresses the issued radius, including during cold start; the underlying frozen/adaptive/selected shadow predictions and delayed residual history are unchanged. This isolates output gating rather than introducing a new fitted conformal quantile. The combined gate preserves the selective radius cap. The gate is causal relative to the replay decision timestamp, not proof of causal online availability of the oracle initial reference pose. The same retrospectively eligible windows and label assumptions remain.

For 5 s feedback, nominal 95%, caps 0.25/0.75 m at 1/3 s:

| Mirror / horizon | Selective baseline acceptance / coverage | Dense quality pass | Dense combined acceptance / coverage / covered-all | Sparse-tolerant combined acceptance / coverage / covered-all |
|---|---:|---:|---:|---:|
| Dataset4 / 1 s | 97.31% / 97.16% | 93.97% | 92.15% / 97.56% / 89.90% | 96.95% / 97.15% / 94.19% |
| Dataset4 / 3 s | 92.64% / 96.96% | 93.94% | 87.45% / 97.28% / 85.06% | 92.64% / 96.96% / 89.83% |
| Dataset9 / 1 s | 79.70% / 94.05% | 0% | 0% / undefined / 0% | 79.44% / 94.03% / 74.69% |
| Dataset9 / 3 s | 31.00% / 84.35% | 0% | 0% / undefined / 0% | 31.00% / 84.35% / 26.15% |

The strict gate rejects all Dataset9 windows: conditional coverage is undefined, not 100%. The tolerant gate leaves the prior failure essentially unchanged. Dense gating also removes useful Dataset4 predictions. Thus simple cadence thresholds detect a recording difference but do not solve the calibration problem. Denominators are the retrospective evaluable windows, not all nominal windows or time spent navigating.

**Controlled cadence sensitivity, not new independent observations.** Within Dataset4 only, greedily retain the first command and subsequent commands at least 120 ms after the last retained command. This reduces 95,818 commands to 10,901. Compare original and thinned streams on identical surviving initial reference timestamps, same reference endpoints and frozen model; recompute forecast residuals and adaptive histories on each matched subset separately.

| Horizon | Matched windows | Mean error original / thinned (cm) | Frozen coverage original / thinned | Adaptive 5 s original / thinned |
|---|---:|---:|---:|---:|
| 1 s | 1,069 | 1.358 / 1.007 | 96.82% / 96.26% | 95.23% / 95.51% |
| 3 s | 365 | 5.006 / 3.881 | 96.16% / 95.62% | 95.89% / 95.89% |

Simple thinning does not reproduce the catastrophic Dataset9 frozen coverage of 7.82% / 7.55% on these matched subsets. It is not proof that cadence has no effect: thinning changes eligibility, command age and sampled command values, and the matched subset excludes rejected windows. Lower error on surviving windows must not be interpreted as a benefit of missing data. Source identity, synchronization, command semantics, distribution and selection effects remain possible confounders. The official Dataset9 archive was not downloaded or matched.

Verification: 16 prefix-truncation checks for quality features, 16 future-residual mutation checks for prior-policy radii, 32 prior-baseline metric comparisons (counts and radii at numerical tolerance), all passed in isolated JavaScript. No native CLI execution, independent replication, current green CI or new physical trial. The native script validates Git blob hashes and row counts. [Replay code](experiments/eval_mrclam_data_quality.mjs) · [Complete numerical results](results/mrclam_data_quality_2026-12-13.json).

### 8.7 C02.6 exact mathematical software controls

The independent audit enumerates finite score vectors, possible held-out indices, two-group score vectors, and feasible acceptance/miss count combinations. These are exact combinatorial checks, not synthetic or recorded robot observations and not empirical coverage estimates for a robot.

| Control | Passed |
|---|---:|
| Ternary score vectors, n+1=2..8, six levels (50/60/75/90/95/99%), including ties | 59,022 |
| Distinct score rank equality, seven sample sizes and six levels | 42 |
| Two-group quantile domination, group sizes 1..4 and six levels | 86,400 |
| Feasible finite selection/miss count bound, totals 1..40 | 135,750 |
| Counterexamples and finite-quantile threshold assertions | 3 |
| Total assertion cases | 281,217 |

The isolated JavaScript execution checked all categories; the rank checks were extended to lower levels and re-executed to include nontrivial tied-score finite quantiles. The selection-count audit is an algebraic consistency check rather than evidence of probabilistic assumptions. The counterexample has 95% unselected coverage, 5% acceptance, and 0% issued coverage; the rolling shift example misses the next positive score after 32 zero scores. The checks complement, not replace, the mathematical proofs. No new raw-data replay, native CLI run, independent experiment, physical trial or green CI is claimed. [Audit script](experiments/audit_coverage_contract.mjs) · [Results](results/coverage_contract_2026-12-13.json).

### 8.8 C02.7 — native PyTorch recorded-data pilot

A native CPU execution (PyTorch 2.10.0+cpu, NumPy 2.3.5) trained five separate 2→64→64→1 MLPs with ReLU and 0.1 dropout, matching the existing drift-network architecture. The locally executed pilot uses an equivalent Sequential implementation rather than importing the existing class. No GPU or ROS execution is claimed.

**Data and sampling.** The ten pinned Dataset1 blobs (925,919 parsed rows, retrieved by GitHub blob identifiers with expected ASCII lengths) were processed in an isolated JavaScript connector. Chronological nearest-reference endpoints and preceding commands used the 50 ms nominal timestamp and 100 ms command-age rules; integration used actual endpoint duration. The five 1 s eligible counts were 1,471/1,484/1,481/1,433/1,482, matching the earlier counts. Select 40 rows per robot at indices floor((j+0.5)*N/40), j=0..39, and transfer only absolute linear/angular commands and radial errors as rounded integer triples at 1e-7 resolution. Five deterministic modular transfer checksums matched; they are not cryptographic source verification. Local direct raw-source retrieval was unavailable. The new Python source-reconstruction path verifies Git blob SHA-1 and lengths, but has not yet been executed against all raw files; the native run used the transferred derived triples.

**Protocol.** Five cyclic 3/1/1 robot train/calibration/test folds (120/40/40 rows); training-only feature means, standard deviations and target scale; seeds 2036–2040, 100 epochs, Adam 1e-3, batch size 128, single CPU thread and deterministic algorithms. MC inference uses 32 dropout passes with fixed per-split seeds and scale floor 1 mm. Compare fixed radial quantile, additive residual calibration and normalized residual calibration of MC mean/standard deviation on exactly the same 200 test windows. Nominal 99% is not evaluated: 40 calibration scores cannot produce a finite conformal order statistic at 99%. The sample and hyperparameters are exploratory, not a held-out session protocol.

| Nominal | Method | Covered / 200 | Pooled coverage | Worst robot | Mean radius (cm) |
|---|---|---:|---:|---:|---:|
| 90% | Fixed | 180 | 90.0% | 82.5% | 6.131 |
| 90% | Neural additive | 179 | 89.5% | 85.0% | 4.292 |
| 90% | Neural MC dropout | 182 | 91.0% | 87.5% | 3.734 |
| 95% | Fixed | 191 | 95.5% | 92.5% | 6.943 |
| 95% | Neural additive | 192 | 96.0% | 92.5% | 4.976 |
| 95% | Neural MC dropout | 194 | 97.0% | 92.5% | 4.412 |

At 95%, MC dropout mean radius is 36.46% smaller than the matched fixed baseline, descriptively. All methods miss nominal coverage for at least one robot. No superiority or statistical significance is inferred. The dropout dispersion is not a validated physical covariance or a complete aleatoric uncertainty estimate. There is no comparison against the older log-linear model on this exact subset, and the 3 s horizon remains unexecuted in this pilot.

Two native runs on identical transferred triples produced byte-identical report and five checkpoints; all five checkpoint SHA-256 digests were independently rechecked locally. The JSON preserves exact per-fold counts, means, seeds and digests. Checkpoint binaries are available separately from the local run, not committed to this repository. The native training core was executed; the repository wrapper and source reconstruction remain to be tested end-to-end. No new independent session, physical trial or green CI claim. [Pilot code](experiments/eval_mrclam_neural_pilot.py) · [Numerical report](results/mrclam_neural_pilot_2026-12-13.json).

### 8.9 C02.7 — two-horizon native pilot and matched log-linear comparison

The ten pinned Dataset1 blobs were retrieved again by identifier and expected ASCII length; parsed row counts matched the previous 925,919-row audit. The chronological extractor from section 8.8 yields 484/492/491/470/491 eligible 3 s windows. The same 40-per-robot midpoint sampling and rounding protocol was applied at 3 s, producing 200 additional recorded-derived horizon-window observations; all five new transfer checksums matched. Native raw-source network access remained unavailable. The 1 s pilot was rerun on its existing transferred triples. There are now 400 horizon-window observations in the combined pilot, not 400 independent observations.

Native CPU PyTorch 2.10.0+cpu, NumPy 2.3.5; ten models, 100 epochs each; 120/40/40 train/calibration/test rows per fold; seeds 2036–2040 and 2056–2060. The architecture and MC inference protocol are unchanged. A matched log-linear baseline fits standardized |v|, |w|, |v*w| features with 400 gradient steps, clipped log scale and gradient, and the previous radial Gaussian NLL objective using the exact same train/calibration/test subsets. The 1 s fixed, additive and MC results reproduced all 30 fold/level/method metric records exactly (counts and radii); all five 1 s model tensors and normalization values matched the earlier checkpoints exactly. All ten new checkpoint SHA-256 digests were checked locally. Checkpoints were supplied separately, not committed. The new executable script uses the transferred triples; direct Python raw-file reconstruction remains unexecuted.

| Horizon | Nominal | Method | Covered / 200 | Worst robot | Mean radius (cm) |
|---|---:|---|---:|---:|---:|
| 1 s | 90% | Fixed | 180 | 82.5% | 6.131 |
| 1 s | 90% | Log-linear | 184 | 87.5% | 3.911 |
| 1 s | 90% | Neural additive | 179 | 85.0% | 4.292 |
| 1 s | 90% | Neural MC dropout | 182 | 87.5% | 3.734 |
| 1 s | 95% | Fixed | 191 | 92.5% | 6.943 |
| 1 s | 95% | Log-linear | 192 | 90.0% | 4.468 |
| 1 s | 95% | Neural additive | 192 | 92.5% | 4.976 |
| 1 s | 95% | Neural MC dropout | 194 | 92.5% | 4.412 |
| 3 s | 90% | Fixed | 182 | 85.0% | 18.687 |
| 3 s | 90% | Log-linear | 180 | 80.0% | 12.104 |
| 3 s | 90% | Neural additive | 181 | 82.5% | 13.479 |
| 3 s | 90% | Neural MC dropout | 179 | 80.0% | 11.473 |
| 3 s | 95% | Fixed | 192 | 92.5% | 20.756 |
| 3 s | 95% | Log-linear | 188 | 85.0% | 13.817 |
| 3 s | 95% | Neural additive | 192 | 92.5% | 14.903 |
| 3 s | 95% | Neural MC dropout | 191 | 90.0% | 13.386 |

At nominal 95%, MC dropout has smaller mean radius than fixed (about 36.5% and 35.5% at 1/3 s), but the improvement over the matched log-linear baseline is only about 1.2% and 3.1%, respectively. MC dropout at 3 s covers one fewer window than fixed or additive and has lower worst-robot coverage; at 90% it misses the pooled nominal target at 3 s. No method meets the 95% target in every robot at either horizon. These paired descriptive results do not establish superiority, independence, significance or the mathematical assumptions of section 4.2a. A max-group comparison needs a separate matched 2/2/1 protocol and is not included here. The full 9,779-window native run, 99% finite calibration, independent sessions, physical trials and current green CI remain pending.

[Native two-horizon training code](experiments/eval_mrclam_neural_two_horizons.py) · [Per-fold results and checkpoint hashes](results/mrclam_neural_two_horizons_2026-12-13.json). Reproduce the executed core with the private checksum-matched integer triples for both horizons: `python contributions/02_uncertainty_calibration/experiments/eval_mrclam_neural_two_horizons.py packed1.csv packed3.csv /tmp/c02-two-horizons`. Do not redistribute raw recordings or derived individual rows until source terms are verified.

### 8.10 C02.7 — matched neural robust-group calibration

The two-horizon pilot is extended with a cyclic **2/2/1** robot split: test robot i, calibration robots i+1 and i+2, training robots i+3 and i+4 (modulo five). This is a new fit, not a recalibration of the previous 3/1/1 models. All four models and both policies use the same test rows in each fold. The same ten pinned Dataset1 blobs were retrieved by identifier and ASCII length (925,919 parsed rows); the chronological actual-duration extractor yielded the original 7,351 one-second and 2,428 three-second eligible windows, and all ten midpoint-sample modular checksums matched the earlier 400 derived observations. The private rounded triples, not raw files, were used for native training; these are neither new independent observations nor cryptographic verification of source bytes.

Native CPU PyTorch 2.10.0+cpu, NumPy 2.3.5, deterministic one-thread execution; 80 training, 40+40 calibration and 40 test rows per fold; ten fresh fits per run, 100 epochs each, seeds 2036–2040 and 2056–2060. Architecture, MC passes, log-linear objective and training-only normalization follow section 8.9. For each fixed/log-linear/additive/MC score, use the pooled finite split-conformal order statistic or the maximum of the two group-specific order statistics. At 95%, the ranks are 77 of 80 and 39 of 40, respectively. The same MC predictions are reused within each policy comparison, with positive scale and nonnegative radius clipping. At 99%, a 40-row group cannot yield a finite order statistic; it is not evaluated. All 80 fold/level/model domination assertions passed (max-group quantile and radius at least pooled). This is deterministic domination on these matched rows, not a guarantee of exchangeability or unseen-group coverage.

| Horizon | Method | Pooled covered / 200 | Max-group covered / 200 | Worst robot pooled / max | Mean radius pooled / max (cm) |
|---|---|---:|---:|---:|---:|
| 1 s | Fixed | 191 | 193 | 95 / 95% | 6.8851 / 7.0442 |
| 1 s | Log-linear | 190 | 195 | 90 / 95% | 4.2418 / 4.5695 |
| 1 s | Neural additive | 189 | 191 | 90 / 92.5% | 4.8609 / 5.0251 |
| 1 s | Neural MC dropout | 191 | 193 | 90 / 90% | 4.3265 / 4.6436 |
| 3 s | Fixed | 188 | 197 | 87.5 / 95% | 20.4163 / 21.4906 |
| 3 s | Log-linear | 191 | 193 | 92.5 / 92.5% | 14.1476 / 14.9658 |
| 3 s | Neural additive | 190 | 195 | 85 / 95% | 15.2151 / 15.7559 |
| 3 s | Neural MC dropout | 192 | 195 | 92.5 / 95% | 13.2124 / 13.7322 |

At nominal 95%, MC max-group at 3 s covers at least 38/40 windows in every robot, with 36.1% smaller mean radius than matched fixed max-group and 8.2% smaller than matched log-linear max-group. It does not reach the 95% worst-robot target at 1 s; log-linear max-group does, at slightly lower mean radius. At 90% MC max-group has pooled 92% at both horizons but worst-robot coverage 87.5% / 82.5%. Max-group increases or preserves empirical coverage and radius relative to pooled by construction; it does not necessarily meet the nominal target. These exploratory shared-session comparisons do not support a superiority, independent generalization or significance claim. The previous pilot was already examined when designing this extension.

Two independent invocations of the native script on the same transferred triples produced byte-identical report and ten checkpoints (20 total fits, 2,000 epochs across invocations). All ten first-run SHA-256 checkpoint digests were independently rechecked locally. The numerical report retains both nominal levels, per-fold quantiles, counts, mean radii, split identities and checkpoint hashes; binaries are supplied separately, not committed. Full native raw-source evaluation, independent sessions, physical trials and current green CI are still pending. The eight PR #373 workflows failed; no protection changes. Reproduction on the private checksum-matched triples:

```bash
python contributions/02_uncertainty_calibration/experiments/eval_mrclam_neural_robust_group.py packed1.csv packed3.csv /tmp/c02-neural-robust
```

[Native matched ablation](experiments/eval_mrclam_neural_robust_group.py) · [Numerical report](results/mrclam_neural_robust_group_2026-12-13.json). Do not redistribute raw recordings or individual derived rows until source terms are verified.

### 8.11 C02.7 — full-window classical comparison; neural completion gate remains open

A separate isolated JavaScript replay retrieved all ten pinned blobs by identifier, checked ASCII lengths and recomputed Git blob SHA-1 (10/10; SHA-1 implementation checked against the standard abc test vector), and parsed 925,919 rows. Using the chronological actual-endpoint-duration extractor of section 8.10 without midpoint subsampling, the eligible counts are 7,351 (1 s) and 2,428 (3 s). Fixed and log-linear models were evaluated under the cyclic 2/2/1 split with pooled and max-group calibration at 90/95/99%. At 95%:

| Horizon | Method | Pooled coverage | Max-group coverage | Worst robot pooled / max | Mean radius pooled / max (cm) |
|---|---|---:|---:|---:|---:|
| 1 s | Fixed | 94.93% | 95.80% | 93.32 / 94.49% | 6.74 / 6.81 |
| 1 s | Log-linear | 94.99% | 95.96% | 93.23 / 93.86% | 3.93 / 3.97 |
| 3 s | Fixed | 94.89% | 95.43% | 91.12 / 91.94% | 19.91 / 20.08 |
| 3 s | Log-linear | 94.85% | 95.96% | 92.34 / 92.55% | 12.65 / 14.09 |

All four max-group results miss the nominal worst-robot target, despite exceeding pooled nominal coverage. Full-window classical summary: [JSON](results/mrclam_full_matched_classical_2026-12-13.json). Per-fold classical records were not retained in this summary; native parity remains unverified. These are shared-session results, not independent generalization.

The new [full native runner](experiments/eval_mrclam_neural_robust_full.py) uses the existing pinned raw-source loader and chronological extractor, checks all expected robot counts, handles unequal calibration group sizes and includes 99% finite order statistics. Local CPU software controls on deterministic synthetic arrays of 99–103 rows per group checked the 99% boundary, all 60 fold/method/level domination comparisons, exact repeat report and five checkpoint hashes. These are software controls only, not robotic observations. The raw-source CLI and full neural training are unexecuted because the local runtime cannot resolve raw.githubusercontent.com. No full neural coverage or latency/RAM claim is made.

```bash
python contributions/02_uncertainty_calibration/experiments/eval_mrclam_neural_robust_full.py --data-root /path/to/UTIAS-practice --out /tmp/c02-full-native
```

Completion requires actual full native execution and reproducibility, independent sessions, prespecified empirical targets and justified statistical uncertainty, integration and timing validation, physical evidence where required, and successful CI. A failing scientific result remains a valid result, not a passed acceptance gate. Do not select or tune methods against final held-out data merely to reach the target.

### 8.12 C02.1–C02.6 — full chronological delayed-feedback replay

The full Dataset1 core re-read and SHA-1 verified all 10 pinned source blobs (925,919 parsed rows; 7,351 one-second and 2,428 three-second windows). Fixed max-group calibration, rolling fixed-residual calibration and selective rolling calibration were compared on the same recorded windows at 90/95/99% and simulated feedback delays 0/5/30 s. The rolling history includes only labels with endpoint + delay <= decision time; min/max history 32/128. Selective issuance additionally requires command age <= 50 ms and finite radius <= 0.10/0.25 m at 1/3 s. These caps and age limit are exploratory design choices, not validated physical clearance requirements. Fixed and rolling use no issuance cap. Seven software controls passed, including finite-quantile boundary, future label mutation, cold start, stale command gate and radius cap. This core is not the previous learned scale selective policy.

Nominal 95%, delay 5 s:

| Horizon | Policy | Pooled coverage | Worst robot | Issued / eligible | Mean radius (cm) |
|---|---|---:|---:|---:|---:|
| 1 s | Fixed max-group | 95.80% | 94.49% | 7351/7351 | 6.809 |
| 1 s | Rolling | 95.16% | 94.68% | 7351/7351 | 6.575 |
| 1 s | Selective | 95.07% | 94.53% | 7140/7351 | 6.569 |
| 3 s | Fixed max-group | 95.43% | 91.94% | 2428/2428 | 20.085 |
| 3 s | Rolling | 95.43% | 95.11% | 2428/2428 | 19.967 |
| 3 s | Selective | 95.38% | 94.98% | 2250/2428 | 19.964 |

At 30 s rolling worst-robot coverage at 3 s falls to 94.68%. Selective coverage is conditional on issuance; covered/all is separately retained. The rolling policy is a delayed rolling quantile, not a proof of online distribution-free validity. Window extraction still uses an oracle initial pose and retrospective endpoint availability. Source duplicate and gap counts are recorded; official archive identity and independent clock verification remain open.

[Executed core](experiments/c02_full_delayed_replay.mjs) · [Full per-fold results](results/c02_full_delayed_replay_2026-12-13.json) · [Native Node entrypoint](experiments/replay_c02_full_delayed.mjs). Isolated JavaScript core executed; native Node CLI parity remains unexecuted.

### 8.13 C02.8 — prospective frozen-policy holdout on mirror Dataset2/3

[Protocol](results/c02_external_session_protocol_2026-12-13.json) was committed at 9829a167ca320fcf616f512f499607b9b7de1354 before reading these source contents. Two third-party mirrors have matching tree blob IDs and sizes for all 20 files; primary mirror bytes were re-read and SHA-1 checked 20/20. Dataset2: 1,134,998 source rows, 9,130/3,039 eligible 1/3 s windows. Dataset3: 1,253,088 rows, 8,403/2,806 windows. Total additional 23,378 eligible horizon-windows; horizons overlap and sessions are not independent sites. All 180 future-residual mutation checks passed; no retrieval/processing errors. All three methods, levels and feedback delays were retained. No retuning between sessions. Frozen radii come from same-robot-ID Dataset1 fold; rolling history resets per stream.

At nominal 95%, 5 s simulated delay, frozen fixed coverage overall / worst robot: Dataset2 1 s 97.82/97.33%, 3 s 97.40/95.77%; Dataset3 1 s 98.32/97.20%, 3 s 98.18/96.73%. All four fixed descriptive targets passed. Rolling and selective failed at least one robot in every session/horizon condition. The selective issuance target >=90% per robot is a proposed engineering screen recorded before replay, not an accepted safety requirement.

[Dataset2 full results](results/c02_external_dataset2_2026-12-13.json) · [Dataset3 full results](results/c02_external_dataset3_2026-12-13.json) · [Local replay and parity CLI](experiments/replay_c02_external.mjs). Source: [official MR.CLAM](https://asrl.utias.utoronto.ca/datasets/mrclam/); matching mirror IDs do not prove official archive equality or licensing. The default-branch exact-term search did not identify previous Dataset2/3 references, but cannot prove they were never inspected. These are additional recorded sessions at the same original site; no independent lab/platform or live actuation claim.

C02.6: the conditional split-conformal propositions in section 4.2a still require justified exchangeability. Two external sessions are not enough to validate the proposed session-max contract: finite 95%/99% session calibration requires at least 19/99 suitable calibration sessions respectively, disjoint from training and final testing. Do not construct binomial intervals from dependent windows or count repeated policy outputs as observations. The new results are descriptive and not population-level guarantees.

### 8.14 C02.7, C02.9 and C02.10 — native execution gates and candidate interface

[Full native audit](experiments/audit_mrclam_full.py) checks ten folds, 48 model/policy/horizon/level summaries, checkpoints, 24 aggregate classical comparisons and exact report repeat; the classical per-fold reference is still absent. A [full replay workflow](../../.github/workflows/c02-full-native-validation.yml) now requests two full CPU PyTorch runs and captures process training wall time and peak RSS. Local Python still cannot resolve raw.githubusercontent.com or api.github.com; no full native neural report or new green CI claim.

An experimental [C02–C03 candidate gate](../03_belief_risk_planning/code/c02_route_gate.py) calls C03's existing risk_tradeoff_analyzer. It rejects missing, stale, future, mismatched-horizon, invalid or over-cap radii and invalid candidate risk scores; no radius is substituted for abstention. Candidate selection requires supplied minimum clearance >= footprint + radius; this scalar screen is not a continuous-trajectory or physical safety certificate. Risk scores remain separate from radial error; HOLD is a software output, not a verified stop actuator. Twelve local Python software tests passed against an exact Git-blob-matched copy of the C03 analyzer. In 2,000 synthetic two-candidate calls (100 warmup), p50/p95/p99 latency 0.024527/0.052810/0.147641 ms, max 0.634751 ms; whole-process peak RSS 97,164 KiB on Linux x86_64/Python 3.13.5. This includes neither neural inference, planning search, sensor IO nor ROS2. [Measured artifact](results/c02_c03_route_gate_2026-12-13.json) · [Tests and benchmark](../03_belief_risk_planning/code/test_c02_route_gate.py). Physical and end-to-end gates remain open.

Reproduce with local exact mirror checkouts and fresh output files:

```bash
node contributions/02_uncertainty_calibration/experiments/replay_c02_full_delayed.mjs /path/to/UTIAS-practice /tmp/c02-delayed.json
node contributions/02_uncertainty_calibration/experiments/replay_c02_external.mjs /path/to/EKF_in_MRCLAM 2 /tmp/c02-dataset2.json
node contributions/02_uncertainty_calibration/experiments/replay_c02_external.mjs /path/to/EKF_in_MRCLAM 3 /tmp/c02-dataset3.json
python contributions/03_belief_risk_planning/code/test_c02_route_gate.py
```

## 9. Learning models and ablation design

- Historical scalar global scale and quantile-bin calibrators are not equivalent to the recorded-data radial forecasting model.
- The recorded MR.CLAM log-linear scale uses 400 gradient steps, training-only features/normalization and disjoint robot fit/calibration/test roles within a shared session.
- Robust ablation compares fixed/learned and pooled/max-group under identical forecast errors and splits; cross-session evaluation freezes the chosen Dataset1 fold.
- The existing two-input SimpleDriftUncertaintyNet (2→64→64→1 with MC dropout) real-data evaluator is present, but [PR #329](https://github.com/panagiotagrosdouli/DynNav/pull/329) explicitly did not execute it; verify native training and artifacts before claims. The separate five-feature network is not evaluated by fabricating missing SLAM features.
- Selective cap, last-32 monitor, 10% threshold and feedback delays are exploratory choices made after previous results were known. Final evaluation requires predeclared selection rules and untouched sessions.

## 10. Statistical analysis and correctness

Coverage, sharpness, NLL where available, worst-group coverage, acceptance, covered/all and mode counts must be reported separately. The same windows are evaluated by multiple methods; horizons overlap and robot folds share a session. No binomial independence of windows or confidence interval based on an inflated sample count is assumed. Use paired comparisons and session-level or justified block-based uncertainty estimates in confirmatory work; report counts and uncertainty by session. No new significance claim is made here.

Source parsers check column counts, finite values and nondecreasing timestamps; forecast selection uses a preceding command within 100 ms and reference endpoint tolerance of 50 ms. Nearest initial/end reference and retrospective endpoint acceptance are not a live sensing contract. Reported 24 adaptive and 32 selective future-residual mutation tests check prefix decisions under specific mutations, not every possible source or timing failure. The code review confirms the selective policy explicitly checks the cap and delayed label availability.

**CI status at pre-documentation commit** [dd182246](https://github.com/panagiotagrosdouli/DynNav/commit/dd1822465edd0d3f0940d5527b82e4c4b3993c02): all eight PR workflows failed. [CI run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49151003798), [documentation run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49151003900). The base main commit also had failed CI, documentation and experiment-suite push workflows. Job logs returned 404 BlobNotFound and step summaries were empty; the cause is unverified. No new execution of raw-data replay or native tests is claimed by this documentation consolidation.

## 11. Reproduction and code map

Run from the repository root with exact pinned source checkouts. These are retained commands, not a claim that the commands were executed during documentation consolidation.

```bash
node contributions/02_uncertainty_calibration/experiments/eval_mrclam_three_way_uncertainty.mjs contributions/02_uncertainty_calibration/results/mrclam_three_way_uncertainty.json /path/to/UTIAS-practice
node contributions/02_uncertainty_calibration/experiments/audit_mrclam_robot_coverage.mjs
node contributions/02_uncertainty_calibration/experiments/eval_mrclam_robust_group.mjs /path/to/UTIAS-practice /tmp/c02-robust-results.json
node contributions/02_uncertainty_calibration/experiments/eval_mrclam_cross_session_adaptive.mjs /path/to/pinned/mirror
node contributions/02_uncertainty_calibration/experiments/eval_mrclam_selective_shift.mjs /path/to/pinned/mirror
node contributions/02_uncertainty_calibration/experiments/eval_mrclam_data_quality.mjs /path/to/pinned/mirror
node contributions/02_uncertainty_calibration/experiments/audit_coverage_contract.mjs
python contributions/02_uncertainty_calibration/experiments/eval_mrclam_neural_pilot.py --data-root /path/to/UTIAS-practice --out /tmp/c02-neural-pilot
python contributions/02_uncertainty_calibration/experiments/eval_uncertainty_calibration.py
```

| Artifact | Purpose |
|---|---|
| [Python calibrator](code/uncertainty_calibrator.py) | Historical scalar calibration |
| [Real PyTorch evaluator](experiments/eval_mrclam_pytorch_drift.py) | Native real-data training/replay gate |
| [Three-way replay](experiments/eval_mrclam_three_way_uncertainty.mjs) | Recorded reference/command evaluation |
| [Robot audit](experiments/audit_mrclam_robot_coverage.mjs) | Stratified archived summary audit |
| [Robust group replay](experiments/eval_mrclam_robust_group.mjs) | Matched 2x2 ablation |
| [Cross-session replay](experiments/eval_mrclam_cross_session_adaptive.mjs) | Frozen model and delayed feedback |
| [Selective replay](experiments/eval_mrclam_selective_shift.mjs) | Bounded radius and abstention |
| [Data-quality replay](experiments/eval_mrclam_data_quality.mjs) | Causal command gate and matched thinning sensitivity |
| [Coverage contract audit](experiments/audit_coverage_contract.mjs) | Exact combinatorial controls, not robotic data |
| [Native neural pilot](experiments/eval_mrclam_neural_pilot.py) | CPU training on 200 recorded-derived windows; raw-source reconstruction pending |
| [Two-horizon neural pilot](experiments/eval_mrclam_neural_two_horizons.py) | 400 horizon-window observations, matched log-linear baseline |
| [Neural robust group pilot](experiments/eval_mrclam_neural_robust_group.py) | Matched 2/2/1 native pooled/max-group ablation |
| [Results](results/) | Retained numerical artifacts |
| [Deep validation report](DEEP_VALIDATION_REPORT.md) | Historical commands, CI and generated-data controls |

The native CLI source hash checks are implemented; reported JS core executions are distinct from native Node runs. Independent replay requires matching pinned source bytes, frozen model, exact result fields and documented environment. Use temporary outputs rather than overwriting retained evidence.

## 12. ROS 2 and physical robotics

Historical [ROS 2 DDS run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/42706526701) transmitted all 120 archived generated-grid samples and computed 95% sample coverage with calibration from separate maps. This is actual software communication, not live physical localization or actuation. The recorded MR.CLAM experiments assume oracle initial poses and delayed reference feedback; they do not produce validated live pose covariance.

Proposed C03 interface (not deployed or validated):

```text
prediction, horizon_s, radius_m_or_null, issued,
policy_mode, feedback_age_s, data_quality_status
```

A downstream consumer must treat abstention or unavailable feedback as a distinct unavailable-uncertainty state, not as zero risk. A tested fallback, timestamp/extrinsics audit, latency limits and controlled physical validation are required before physical control use.

## 13. Literature and novelty boundary

The research uses established concepts: uncertainty calibration, heteroscedastic regression, empirical/conformal quantiles, online adaptation and selective prediction. The official MR.CLAM reference is linked in section 6. The particular combination of delayed shadow monitoring, model selection and bounded radius is an exploratory DynNav design, not a claim of first publication or superiority over the existing literature. A systematic prior-art comparison against modern adaptive conformal and selective-risk baselines remains necessary. No unrestricted distribution-free conditional coverage theorem is claimed. C02.6 applies the established split-conformal rank theorem and elementary selection/union bounds; the session-level proposal is a protocol, not a novel theorem or validated result. References: [Angelopoulos & Bates (2023), doi:10.1561/2200000101](https://doi.org/10.1561/2200000101); [Barber et al. (2021), doi:10.1093/imaiai/iaaa017](https://doi.org/10.1093/imaiai/iaaa017); [Gibbs & Candès (2021), Adaptive Conformal Inference Under Distribution Shift](https://arxiv.org/abs/2106.00170). The current rolling quantile is not the ACI algorithm and does not inherit its long-run frequency guarantee.

## 14. Roadmap and publication gates

Six methodological stages have partial or exploratory recorded-data evidence (including C02.7); C02.6 adds a formal contract and exact software controls, with application validation still open. No stage is certified by a merge.

| Gate | State | Acceptance evidence needed |
|---|---|---|
| C02.1 recorded-data validation | Partial | Official source identity, clocks and independent reference |
| C02.2 robust group calibration | Exploratory | Prespecified group metrics on untouched sessions |
| C02.3 delayed online calibration | Exploratory | Real label availability and independent time-series replay |
| C02.4 selective shift-aware calibration | Exploratory | Risk-coverage target, matched sharpness and independent validation |
| C02.5 data-quality / timestamp validation | Partial / exploratory | Official archive identity and clocks, independent sessions, controlled dropout and offset sensitivity |
| C02.6 mathematical coverage guarantees | Partial — proofs and exact controls | Verify exchangeability/sampling assumptions or justify a dependence-aware alternative; confirm on untouched sessions |
| C02.7 native neural training | Partial — two-horizon CPU pilot and matched 2/2/1 robust-group comparison | Full 9,779-window raw-source native replay and independent session validation |
| C02.8 independent generalization | Partial — two frozen-policy external mirror sessions | Verify official archive identity, independent sites, sufficient independent sessions and native neural generalization |
| C02.9 C02–C03 integration | Partial — candidate gate, 12 native software tests | Paired real-map/trajectory evaluation and validated stop/fallback in ROS2 |
| C02.10 native latency and RAM | Partial — candidate gate measured locally | Full trained neural inference, search, ROS2 end-to-end timing and robot hardware memory |

Additional publication gates: reproducible CI, source reuse terms, prior-art audit, justified statistical intervals, independent confirmation and physical commissioning. The immediate next step is completing C02.7 full native raw-source training with matched baselines and robust-group ablation before C02.8 independent generalization; independent source/clock verification and scope-matched validation of the C02.6 contract remain open in parallel. Do not tune Dataset9 until it appears successful.

## 15. Living documentation policy

This README is the central narrative and status record for C02, following the C01 dossier. Every new experiment should update the chronology, methods, actual results (including failures), reproduction links and open gates here in the same PR. Keep machine-readable results, source code and detailed protocols as supporting artifacts, not disconnected status narratives. Record exact commits and CI outcomes; never treat a merge as proof of coverage or physical efficacy. Keep historical results immutable and identify changes in protocol. The Greek README is an earlier summary; this file is the canonical current dossier.

## 16. Retained earlier evidence

- [Historical README at pre-consolidation commit](https://github.com/panagiotagrosdouli/DynNav/blob/dd1822465edd0d3f0940d5527b82e4c4b3993c02/contributions/02_uncertainty_calibration/README.md)
- [Historical deep validation and training report](DEEP_VALIDATION_REPORT.md)
- [Historical scientific upgrade](docs/SCIENTIFIC_UPGRADE.md)
- [Ordered robot-pair audit](https://github.com/panagiotagrosdouli/DynNav/pull/310)
- [Repository-wide authentic-data audit](../../docs/AUTHENTIC_DATA_REPO_AUDIT_2026-12-10.md)

The detailed evidence files retain all previously recorded conditions, including 90/99% levels and negative results. Historical results and experimental implementations remain intact; C02.5 adds a separate replay and numerical artifact; C02.6 adds proofs, counterexamples and exact combinatorial checks without changing the existing replay algorithm; C02.7 adds separate native pilots and reports, including the matched robust-group comparison.

## Historical audit snapshot, 2026-12-10

Estimate empirical uncertainty and evaluate coverage against reference poses.

Verified offline: 2,328 matched Dingo/ground-truth pairs, 699 held out; 95% nominal interval covered 39.77%, test RMSE 0.535 m. Candidate XY alignment only.

Validate clocks and extrinsics, obtain independent sequences and covariance outputs; assess coverage and sharpness.

[C02 experimental scope and outstanding checks](../../docs/RESEARCH_PROGRESS_MATRIX.md#c02)

[Mission results and experimental scope](../../docs/PHASE2_RESULTS.md)

## Same-session real sensor fusion candidate

The original Maidana [RSSI localization experiment 1](https://doi.org/10.5281/zenodo.1219249), already acquired and decoded in [run 49660680230](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49660680230), contains six physical sessions with wheel odometry, GPS, IMU and radio messages. The new [fusion workflow](../../.github/workflows/real-odom-gps-fusion.yml) uses strictly prior recorded wheel poses and actual GPS fixes, a fixed chronological 40% geometric alignment prefix, fixed illustrative covariance, and scores each subsequent GPS fix before assimilating it. It compares odometry-only and GPS persistence on the same observations, and verifies fused output receipt over native ROS2 DDS. It does not claim independent ground truth, absolute localization, calibrated time/extrinsics, IMU fusion or physical DynNav deployment. Execution completed successfully in the original pinned run; see verified results below.

### Verified original fusion results

[Actual native run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49663679216/artifacts/16938288182) processed six original sessions, 759 paired fixes and 459 causal next-fix predictions, all 459 received via ROS 2 DDS. Pooled next-GPS-fix RMSE: 0.34219 m (fusion), 0.64653 m (odometry only), 0.45263 m (GPS persistence). Fusion improves over odometry-only in six sessions and over persistence in five; C_w is worse than persistence. [Retained result and source hashes](../../evidence/native_odom_gps_fusion_verified_2026-12-16.json). No independent absolute ground-truth, IMU fusion, calibrated clock/extrinsics or physical DynNav deployment claim.
