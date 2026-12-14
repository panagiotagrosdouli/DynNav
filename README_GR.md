# DynNav

[Πρόγραμμα datasets C01–C27 — πραγματικές πηγές, εκτελέσεις, αποτελέσματα και εκκρεμότητες](docs/DATASET_EXECUTION_PROGRAM.md)

## ROS 2 Jazzy / Gazebo Harmonic — πραγματικές καταγραφές

| Atlas (LiDAR) | Iris (RGB) | Splat (RGB-D) |
|:---:|:---:|:---:|
| ![Πραγματικά καρέ Atlas](contributions/01_learned_astar/robot/rendered.gif) | ![Πραγματικά καρέ Iris](contributions/11_vlm_navigation_agent/robot/rendered.gif) | ![Πραγματικά καρέ Splat](contributions/23_gaussian_splatting_mapper/robot/rendered.gif) |

Τα GIF προέρχονται από πρωτότυπα καρέ του Gazebo ([run 49300308130](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49300308130)), όχι από σχεδιαστικές απεικονίσεις. [Και τα 26 ρομπότ](robots/README.md) · [Επαλήθευση SHA-256 και ROS bags](robots/rendered_verification_49300308130.json).

**Βίντεο ζωντανού SLAM Toolbox / Nav2 / RViz:** [workflow καταγραφής](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/slam-video.yml). Μετά από ολοκληρωμένη καταγραφή, το artifact `slam-rviz-gazebo-video` περιέχει MP4, GIF, χάρτη και αναφορά πλοήγησης. [Προηγούμενος πραγματικός χάρτης SLAM και έλεγχος ετοιμότητας](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49317505964/artifacts/16769377139) (η δοκιμή πλοήγησης απέτυχε σε εκείνη την εκτέλεση). [Αποτελέσματα RGB-D και 3D reconstruction](robots/rgbd/README.md) · [Νέφος σημείων LiDAR](robots/lidar/map.pcd).

Τα GIF του στόλου αφορούν έλεγχο κίνησης και αισθητήρων, όχι ζωντανό SLAM ή φυσικό ρομπότ. Το νέο βίντεο SLAM δεν έχει ακόμη επαληθευτεί· η έκβαση πλοήγησης καταγράφεται χωριστά.

[Νεότερες εκτελέσεις Gazebo και αποτελέσματα εκπαίδευσης](docs/PHASE2_RESULTS.md)

[Πρόοδος ανά ερευνητική συνεισφορά](docs/RESEARCH_PROGRESS_MATRIX.md) · [Πειραματικά αποτελέσματα και περιορισμοί](docs/SCIENTIFIC_GAPS.md)
## Στόλος 26 ρομπότ — μετρημένη εκτέλεση Gazebo

**26/26 PASS στον έλεγχο κίνησης και επικοινωνίας**, με ROS 2 Jazzy / Gazebo Harmonic: 2.626 δείγματα θέσης, 2.626 μηνύματα οδομετρίας και 2.799 μηνύματα IMU. Τα διαγράμματα προέρχονται από τον εκτελεσμένο simulator, όχι από φυσικά ρομπότ. Η πλήρης επικύρωση των ερευνητικών αποστολών παραμένει χωριστό ζήτημα.

[Κατάλογος ρομπότ και μετρημένες τροχιές](robots/README.md) · [Αποτελέσματα JSON](robots/MEASURED_COMMISSIONING_2026-12-14.json) · [GitHub Actions run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965)


## Στόλος 26 ερευνητικών ρομπότ DynNav — C01–C26

[Δείτε τα 26 ξεχωριστά ρομποτικά μοντέλα, τις αποστολές και τα πειράματα ROS 2/Gazebo](robots/README.md). Κάθε contribution περιλαμβάνει διάγραμμα, SDF, αισθητήρες και τεκμηρίωση. Ο αρχικός έλεγχος μετρά κίνηση στην προσομοίωση, όχι πλήρη επικύρωση όλων των αλγορίθμων ή φυσικών ρομπότ.


[Latest repository-wide authentic-data audit / Νεότερος συνολικός έλεγχος](docs/AUTHENTIC_DATA_REPO_AUDIT_2026-12-10.md) — new recorded-data evidence and unresolved acquisition gates; original evidence history below is preserved.

## Ερευνητικό πρόγραμμα πραγματικών δεδομένων (10/12/2026)

Κάθε C01–C26 έχει αγγλικό και ελληνικό README με την τεκμηρίωση, τα αρνητικά αποτελέσματα και τις επόμενες απαιτήσεις δεδομένων. Ο [δίγλωσσος κατάλογος](docs/AUTHENTIC_CONTRIBUTION_INDEX.md) διακρίνει επαληθευμένες offline αξιολογήσεις, μερική χρήση καταγραφών, εκκρεμή PR και αναγκαία συλλογή δεδομένων. [Πολιτική μετάβασης](docs/AUTHENTIC_DATA_TRANSITION.md). Οι συνθετικοί έλεγχοι λογισμικού παραμένουν χωριστοί· δεν αποτελούν φυσική επικύρωση.


**Συγγραφέας / Researcher:** Panagiota Grosdouli

**History-conditioned safe-return planning για αυτόνομα ρομπότ με action-triggered topology hazards.**

Το DynNav μελετά ένα συγκεκριμένο failure mode στη δυναμική πλοήγηση: δύο εκτελέσεις μπορούν να φτάσουν στο **ίδιο γεωμετρικό state**, αλλά να έχουν διαφορετική μελλοντική recoverability επειδή προηγούμενες ενέργειες του ρομπότ ενεργοποίησαν διαφορετικά environmental hazards.

[English](README.md) · [Ελληνικά](README_GR.md) · [Repository guide](docs/REPOSITORY_GUIDE.md) · [IEEE paper](paper/dynnav_r/main.tex)

> **Κατάσταση:** ενεργό research prototype με retained synthetic/geometric evidence, C++ Nav2 planner και retained action-triggered Gazebo integration evidence. Τα strict Gazebo probes επιβεβαιώνουν εκτέλεση/measurement contracts, όχι σταθερό comparative efficacy effect. Δεν γίνεται claim για safety certification, universal superiority ή physical-robot efficacy.

## Ερευνητικό ερώτημα

> **Μεταφέρει το path history πληροφορία σχετική με τη recoverability που χάνεται σε state-only future-risk models όταν οι ενέργειες του ρομπότ ενεργοποιούν μελλοντικά topology hazards;**

Ο publication-facing planner δουλεύει σε augmented state:

```text
(grid cell, activated hazard history)
```

Το persistent history ενημερώνεται μόνο από **executed transitions**, όχι από planned/imagined transitions.

## Τι έχει υλοποιηθεί

| Layer | Υλοποίηση |
|---|---|
| Planning | shortest, risk-aware, exact history-aware, critical-cut και hard safe-return planners |
| Hazard model | directed action-triggered stochastic topology closures |
| Recoverability | exact future-closure oracle και online approximations |
| Evaluation | paired CRN trials, bootstrap intervals, McNemar/TOST utilities |
| ROS 2 / Nav2 | C++17 `nav2_core::GlobalPlanner` με persistent executed-history state |
| Gazebo | static, time-triggered dynamic και frozen action-triggered protocols |
| Paper | IEEE manuscript με machine-readable evidence manifest και provenance checks |
| Interfaces | Streamlit lab και FastAPI / Next.js research workspace |

Το παλιότερο J0–J3 risk/recoverability layer παραμένει ως controlled research history. Το σημερινό paper core είναι το στενότερο **history-conditioned safe-return** problem.

## Retained evidence snapshot

| Study | State-only / shortest | History-conditioned | Scope |
|---|---:|---:|---|
| 3-module execution, `p=0.8` | 0.992 failure | 0 failure | controlled mechanism |
| Held-out 6/7/8 modules | 0.992 / 0.998 / 1.000 | 0 / 0 / 0 | probability/horizon generalization |
| Fork / L-room / chamber | 0.810 / 0.756 / 0.890 | 0 / 0 / 0 | τρεις frozen hand-authored topologies |
| Joint-cut counterexample | — | cut approximation διαφωνεί με exact σε 9/9 settings | explicit failure boundary |

Το geometric Pareto experiment έδειξε επίσης ότι hard safe-return constraints μπορούν να βρουν το ίδιο safe route σε αυτά τα worlds. Άρα το supported result αφορά κυρίως το **history representation** και όχι claim ότι ένα soft objective κερδίζει πάντα τα hard constraints.

Η authoritative provenance είναι στα [`paper/dynnav_r/evidence_manifest.json`](paper/dynnav_r/evidence_manifest.json) και [`CLAIM_EVIDENCE_MATRIX.md`](CLAIM_EVIDENCE_MATRIX.md).

## Paper

**When the Same Place Is Not the Same State: History-Conditioned Safe-Return Planning under Action-Triggered Topology Hazards**

Το contribution είναι σκόπιμα στενό: action-triggered degradation του return-connectivity, same-state/different-history aliasing, exact augmented-state planning, critical-cut approximation με καταγεγραμμένο adversarial boundary, held-out evaluation και ROS 2/Nav2 integration.

Δεν παρουσιάζονται ως novel τα generic recoverability, safe-return constraints, history-dependent costs ή decision-dependent uncertainty.

## Reviewer path

1. [`paper/dynnav_r/main.tex`](paper/dynnav_r/main.tex) — το επιστημονικό argument και τα αποτελέσματα.
2. [`paper/dynnav_r/evidence_manifest.json`](paper/dynnav_r/evidence_manifest.json) — provenance των runs/artifacts.
3. [`docs/REPOSITORY_GUIDE.md`](docs/REPOSITORY_GUIDE.md) — canonical code/evidence map.
4. [`CLAIM_EVIDENCE_MATRIX.md`](CLAIM_EVIDENCE_MATRIX.md) — τι υποστηρίζεται και τι όχι.
5. [`dynnav/commitment_hazard.py`](dynnav/commitment_hazard.py) — history-trigger model.
6. [`dynnav/planners/commitment_aware_astar.py`](dynnav/planners/commitment_aware_astar.py) — exact reference planner.
7. [`ros2_ws/src/dynnav_nav2_cpp`](ros2_ws/src/dynnav_nav2_cpp) — C++ Nav2 planner.
8. [`ros2_ws/src/dynnav_nav2_benchmark`](ros2_ws/src/dynnav_nav2_benchmark) — ROS/Gazebo validation.

## Canonical repository map

```text
dynnav/                         Python research core
ros2_ws/src/dynnav_nav2_cpp/    C++ Nav2 planner
ros2_ws/src/dynnav_nav2_benchmark/ ROS/Gazebo benchmark
paper/dynnav_r/                  IEEE paper + evidence manifest
results/                         retained experiment outputs
scripts/                         reproducible runners και audits
tests/                           regression/research-contract tests
configs/                         experiment configuration
docs/                            scientific + engineering documentation
app/                             Streamlit research lab
apps/api/ + apps/web/            research API/workspace
contributions/                   exploratory programme, όχι paper evidence
```

Παλαιότερα top-level modules παραμένουν για compatibility και historical experiments. Δεν θεωρούνται όλα validated contributions. Η διάκριση υπάρχει στο [`docs/REPOSITORY_GUIDE.md`](docs/REPOSITORY_GUIDE.md).

## Reproduce το Python core

```bash
git clone https://github.com/panagiotagrosdouli/DynNav.git
cd DynNav
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev,researcher,dashboard]"
ruff check dynnav ros2_ws/src/dynnav_nav2_benchmark
python -m pytest -q
```

## ROS 2 Jazzy / Nav2

```bash
source /opt/ros/jazzy/setup.bash
rosdep install --from-paths ros2_ws/src --ignore-src --rosdistro jazzy -r -y
colcon build --base-paths ros2_ws/src --packages-select dynnav_nav2_cpp dynnav_nav2_benchmark
source install/setup.bash
colcon test --packages-select dynnav_nav2_cpp dynnav_nav2_benchmark
```

Το πρώτο action-triggered Gazebo scenario παγώθηκε πριν από comparative outcomes: trigger `(174,189) -> (175,189)`, closure cell `(181,191)`, probability `0.8`. Retained strict reruns έδωσαν valid end-to-end integration evidence και επιτυχημένη εκτέλεση και για τις τρεις planner conditions, αλλά το DynNavHistory-vs-DynNavShortest exposure effect δεν ήταν σταθερό μεταξύ reruns. Συνεπώς **δεν** υποστηρίζεται Gazebo comparative-efficacy claim.

## Evidence discipline

Publication-facing claim σημαίνει implementation, deterministic regression coverage, frozen config/seed policy, retained machine-readable output, provenance, σωστή paired/statistical analysis και explicit limitation/failure boundary.

Η ισχυρότερη comparative evidence βάση παραμένει synthetic/geometric. Τα επόμενα hardening βήματα είναι probability-miscalibration και partial-observability/delayed-revelation stress tests, καθώς και ευρύτερο predeclared Gazebo study μόνο αν πρόκειται να διατυπωθεί execution-efficacy claim.

[Repository guide](docs/REPOSITORY_GUIDE.md) · [Claims](CLAIM_EVIDENCE_MATRIX.md) · [Protocol](EXPERIMENT_PROTOCOL_V3.md) · [Failure cases](FAILURE_CASES.md) · [Contributing](CONTRIBUTING.md) · [Citation](CITATION.cff) · [License](LICENSE)
