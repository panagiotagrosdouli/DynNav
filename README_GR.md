# DynNav — Ερευνητικό πρόγραμμα αυτόνομης ρομποτικής

**Panagiota Grosdouli** · [English](README.md) · [Επιστημονικό άρθρο](paper/dynnav_r/main.tex) · [Αναπαραγωγή](docs/REPRODUCIBILITY.md)

Το DynNav μελετά αυτόνομη, προσαρμοστική πλοήγηση με επίγνωση κινδύνου και δυνατότητας ανάκαμψης. Ο βασικός επιστημονικός άξονας αφορά σχεδιασμό ασφαλούς επιστροφής με ιστορικό ενεργειών και μεταβαλλόμενη τοπολογία. Το ευρύτερο πρόγραμμα περιλαμβάνει 26 καταχωρισμένες ερευνητικές συνεισφορές και τη χωριστή θεωρητική πρόταση C27.

## ROS 2 SLAM, Gazebo και RViz2

Το [πραγματικό βίντεο MP4/GIF Gazebo και RViz2](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49323193286/artifacts/16772723540) συνοδεύεται από χάρτη SLAM, αναφορά πλοήγησης και SHA-256. Ο baseline Nav2 σε ROS 2 Jazzy πέρασε όλους τους ελέγχους ετοιμότητας: χάρτης 112 × 102 κελιών ανάλυσης 0,05 m, 1.174 γνωστά και 1.077 ελεύθερα κελιά, LiDAR, odometry και TF2. Η ενέργεια στόχου επέστρεψε επιτυχία, αλλά η ανεξάρτητη μετατόπιση ήταν 0,264 m αντί του απαιτούμενου 0,30 m: **αποτυχία στο αυστηρό κριτήριο πλοήγησης**. Πρόκειται για κοινή δοκιμή TurtleBot3 με baseline planner, όχι επικύρωση SLAM σε κάθε ρομπότ ή του planner DynNav.

[Κώδικας καταγραφής](scripts/slam_video/record.sh) · [workflow](.github/workflows/slam-video.yml) · [SLAM/ROS 2](ros2_ws/src/dynnav_bringup/) · [Ανακατασκευή RGB-D](robots/rgbd/README.md) · [Χαρτογράφηση LiDAR](robots/lidar/report.json)

## Ερευνητικά ρομπότ C01–C26

| Atlas — C01 | Iris — C11 | Splat — C23 |
|:---:|:---:|:---:|
| [![Atlas](contributions/01_learned_astar/robot/rendered.gif)](contributions/01_learned_astar/README_GR.md) | [![Iris](contributions/11_vlm_navigation_agent/robot/rendered.gif)](contributions/11_vlm_navigation_agent/README_GR.md) | [![Splat](contributions/23_gaussian_splatting_mapper/robot/rendered.gif)](contributions/23_gaussian_splatting_mapper/README_GR.md) |

**Σύνοψη:** 26/26 μοντέλα πέρασαν τους ελέγχους κίνησης και επικοινωνίας (2.626 θέσεις, 2.626 μηνύματα οδομετρίας, 2.799 IMU). Επαληθεύτηκαν επτά αρχεία καταγραφής, 130 πρωτότυπα PNG και 27.054 μηνύματα ROS. 24 περιορισμένες δοκιμές αποστολής πέρασαν· οι αξιολογήσεις πολιτικής C21 και C22 απέτυχαν. Τα βίντεο αφορούν έλεγχο κίνησης, όχι τις χωριστές αλγοριθμικές αποστολές ή φυσική επικύρωση.

| ID / ρομπότ | Ερευνητικό αντικείμενο | Αναλυτικά README | Δική του καταγραφή | Δοκιμή |
|---|---|---|---|---|
| C01 · Atlas | Μαθησιακός A* | [EN](contributions/01_learned_astar/README.md) · [GR](contributions/01_learned_astar/README_GR.md) | [Καταγραφή](contributions/01_learned_astar/robot/rendered.gif) | Περιορισμένο PASS |
| C02 · Sigma | Βαθμονόμηση αβεβαιότητας | [EN](contributions/02_uncertainty_calibration/README.md) · [GR](contributions/02_uncertainty_calibration/README_GR.md) | [Καταγραφή](contributions/02_uncertainty_calibration/robot/rendered.gif) | Περιορισμένο PASS |
| C03 · Aegis | Σχεδιασμός πεποίθησης και κινδύνου | [EN](contributions/03_belief_risk_planning/README.md) · [GR](contributions/03_belief_risk_planning/README_GR.md) | [Καταγραφή](contributions/03_belief_risk_planning/robot/rendered.gif) | Περιορισμένο PASS |
| C04 · Odysseus | Μη αναστρεψιμότητα και επιστροφή | [EN](contributions/04_irreversibility_returnability/README.md) · [GR](contributions/04_irreversibility_returnability/README_GR.md) | [Καταγραφή](contributions/04_irreversibility_returnability/robot/rendered.gif) | Περιορισμένο PASS |
| C05 · Sentinel | Ασφαλής λειτουργία | [EN](contributions/05_safe_mode_navigation/README.md) · [GR](contributions/05_safe_mode_navigation/README_GR.md) | [Καταγραφή](contributions/05_safe_mode_navigation/robot/rendered.gif) | Περιορισμένο PASS |
| C06 · Relay | Ενέργεια και συνδεσιμότητα | [EN](contributions/06_energy_connectivity/README.md) · [GR](contributions/06_energy_connectivity/README_GR.md) | [Καταγραφή](contributions/06_energy_connectivity/robot/rendered.gif) | Περιορισμένο PASS |
| C07 · Scout | Επόμενη βέλτιστη θέα | [EN](contributions/07_next_best_view/README.md) · [GR](contributions/07_next_best_view/README_GR.md) | [Καταγραφή](contributions/07_next_best_view/robot/rendered.gif) | Περιορισμένο PASS |
| C08 · Guardian | Ανίχνευση ανωμαλιών | [EN](contributions/08_security_ids/README.md) · [GR](contributions/08_security_ids/README_GR.md) | [Καταγραφή](contributions/08_security_ids/robot/rendered.gif) | Περιορισμένο PASS |
| C09 · Convoy | Πλοήγηση πολλών ρομπότ | [EN](contributions/09_multi_robot/README.md) · [GR](contributions/09_multi_robot/README_GR.md) | [Καταγραφή](contributions/09_multi_robot/robot/rendered.gif) | Περιορισμένο PASS |
| C10 · Agora | Άνθρωπος, γλώσσα και ηθική | [EN](contributions/10_human_language_ethics/README.md) · [GR](contributions/10_human_language_ethics/README_GR.md) | [Καταγραφή](contributions/10_human_language_ethics/robot/rendered.gif) | Περιορισμένο PASS |
| C11 · Iris | Οπτικογλωσσική πλοήγηση | [EN](contributions/11_vlm_navigation_agent/README.md) · [GR](contributions/11_vlm_navigation_agent/README_GR.md) | [Καταγραφή](contributions/11_vlm_navigation_agent/robot/rendered.gif) | Περιορισμένο PASS |
| C12 · Nimbus | Diffusion occupancy | [EN](contributions/12_diffusion_occupancy/README.md) · [GR](contributions/12_diffusion_occupancy/README_GR.md) | [Καταγραφή](contributions/12_diffusion_occupancy/robot/rendered.gif) | Περιορισμένο PASS |
| C13 · Orion | Λανθάνον μοντέλο κόσμου | [EN](contributions/13_latent_world_model/README.md) · [GR](contributions/13_latent_world_model/README_GR.md) | [Καταγραφή](contributions/13_latent_world_model/robot/rendered.gif) | Περιορισμένο PASS |
| C14 · Socrates | Αιτιακή απόδοση κινδύνου | [EN](contributions/14_causal_risk_attribution/README.md) · [GR](contributions/14_causal_risk_attribution/README_GR.md) | [Καταγραφή](contributions/14_causal_risk_attribution/robot/rendered.gif) | Περιορισμένο PASS |
| C15 · Pulse | Νευρομορφική αντίληψη | [EN](contributions/15_neuromorphic_sensing/README.md) · [GR](contributions/15_neuromorphic_sensing/README_GR.md) | [Καταγραφή](contributions/15_neuromorphic_sensing/robot/rendered.gif) | Περιορισμένο PASS |
| C16 · Federator | Ομοσπονδιακή μάθηση | [EN](contributions/16_federated_nav_learning/README.md) · [GR](contributions/16_federated_nav_learning/README_GR.md) | [Καταγραφή](contributions/16_federated_nav_learning/robot/rendered.gif) | Περιορισμένο PASS |
| C17 · Cartographer | Σημασιολογικοί τοπολογικοί χάρτες | [EN](contributions/17_topological_semantic_maps/README.md) · [GR](contributions/17_topological_semantic_maps/README_GR.md) | [Καταγραφή](contributions/17_topological_semantic_maps/robot/rendered.gif) | Περιορισμένο PASS |
| C18 · Shield | Τυπικοί μηχανισμοί ασφάλειας | [EN](contributions/18_formal_safety_shields/README.md) · [GR](contributions/18_formal_safety_shields/README_GR.md) | [Καταγραφή](contributions/18_formal_safety_shields/robot/rendered.gif) | Περιορισμένο PASS |
| C19 · Hermes | Σχεδιασμός αποστολής LLM | [EN](contributions/19_llm_mission_planner/README.md) · [GR](contributions/19_llm_mission_planner/README_GR.md) | [Καταγραφή](contributions/19_llm_mission_planner/robot/rendered.gif) | Περιορισμένο PASS |
| C20 · Clarity | Πολυτροπικές εξηγήσεις αποτυχιών | [EN](contributions/20_multimodal_failure_explainer/README.md) · [GR](contributions/20_multimodal_failure_explainer/README_GR.md) | [Καταγραφή](contributions/20_multimodal_failure_explainer/robot/rendered.gif) | Περιορισμένο PASS |
| C21 · Pioneer | Πλοήγηση PPO | [EN](contributions/21_ppo_navigation_agent/README.md) · [GR](contributions/21_ppo_navigation_agent/README_GR.md) | [Καταγραφή](contributions/21_ppo_navigation_agent/robot/rendered.gif) | Αποτυχία αξιολόγησης |
| C22 · Mentor | Curriculum RL | [EN](contributions/22_curriculum_rl/README.md) · [GR](contributions/22_curriculum_rl/README_GR.md) | [Καταγραφή](contributions/22_curriculum_rl/robot/rendered.gif) | Αποτυχία αξιολόγησης |
| C23 · Splat | Gaussian splatting | [EN](contributions/23_gaussian_splatting_mapper/README.md) · [GR](contributions/23_gaussian_splatting_mapper/README_GR.md) | [Καταγραφή](contributions/23_gaussian_splatting_mapper/robot/rendered.gif) | Περιορισμένο PASS |
| C24 · Radiance | Αβεβαιότητα NeRF | [EN](contributions/24_nerf_uncertainty/README.md) · [GR](contributions/24_nerf_uncertainty/README_GR.md) | [Καταγραφή](contributions/24_nerf_uncertainty/robot/rendered.gif) | Περιορισμένο PASS |
| C25 · Resilient | Ανθεκτικότητα σε επιθέσεις | [EN](contributions/25_adversarial_attack_simulator/README.md) · [GR](contributions/25_adversarial_attack_simulator/README_GR.md) | [Καταγραφή](contributions/25_adversarial_attack_simulator/robot/rendered.gif) | Περιορισμένο PASS |
| C26 · Harmonia | Συναίνεση σμήνους | [EN](contributions/26_swarm_consensus/README.md) · [GR](contributions/26_swarm_consensus/README_GR.md) | [Καταγραφή](contributions/26_swarm_consensus/robot/rendered.gif) | Περιορισμένο PASS |

Το [C27 — Θεωρία ανάκαμψης](contributions/27_Recoverability_Theory/README_GR.md) είναι θεωρητική πρόταση χωρίς δικό του καταχωρισμένο ρομπότ/βίντεο. Το [Hybrid A*](contributions/hybrid_learned_astar/README.md) συνδέεται με το C01.

## Οργάνωση αποθετηρίου

| Ενότητα | Πρόσβαση |
|---|---|
| Ρομπότ, SDF, αισθητήρες, οδηγίες | [Κατάλογος στόλου](robots/README.md) |
| Πειράματα, εκπαίδευση, αρνητικά αποτελέσματα | [Phase 2](docs/PHASE2_RESULTS.md) · [Πίνακας προόδου](docs/RESEARCH_PROGRESS_MATRIX.md) |
| Αρχεία και επαλήθευση | [Κατάλογος αρχείων](robots/rendered_archives.json) · [Έκθεση επαλήθευσης](robots/rendered_verification_49300308130.json) |
| Κώδικας | [Πυρήνας](dynnav/) · [ROS 2](ros2_ws/) · [Αποστολές](scripts/research_missions/) · [Rendering](scripts/rendered_fleet/) |
| Επιστημονική τεκμηρίωση | [Κατάσταση](docs/MASTER_RESEARCH_STATUS.md) · [Πραγματικά δεδομένα](docs/AUTHENTIC_DATA_REPO_AUDIT_2026-12-10.md) · [Τεκμήρια](evidence/) |
| Έλεγχοι, πειράματα και άρθρο | [Tests](tests/) · [Experiments](experiments/) · [Paper](paper/) |

Η αναλυτική επιστημονική τεκμηρίωση και οι προηγούμενες μετρήσεις διατηρούνται παρακάτω. [Δίγλωσσος κατάλογος](docs/AUTHENTIC_CONTRIBUTION_INDEX.md).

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


## Ιστορικό εισαγωγικό πλαίσιο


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

