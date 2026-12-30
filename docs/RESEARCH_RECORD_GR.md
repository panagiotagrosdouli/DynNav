# DynNav — Έρευνα αυτόνομης ρομποτικής και ανακτησιμότητας

**Panagiota Grosdouli · Έρευνα ρομποτικής υπό αβεβαιότητα και μεταβολές τοπολογίας που ενεργοποιούνται από ενέργειες**

[English](README.md) · [Οδηγός εκκίνησης](START_HERE.md) · [Ερευνητικό χειρόγραφο](../paper/dynnav_r/main.tex) · [Κατάλογος συνεισφορών](CONTRIBUTION_INDEX.md) · [Αναπαραγωγιμότητα](REPRODUCIBILITY.md)

**Ερευνητικό ερώτημα.** Μπορεί ένα ρομπότ να διακρίνει δύο επισκέψεις στην ίδια γεωμετρική θέση όταν οι εκτελεσμένες ενέργειές του έχουν ενεργοποιήσει διαφορετικούς κινδύνους μελλοντικού αποκλεισμού διαδρομών; Το κεντρικό χειρόγραφο μελετά την αξιοπιστία ασφαλούς επιστροφής υπό συνθήκη ως προς το ιστορικό. Το μοντέλο προβλέπει τη συνδεσιμότητα με καθορισμένο ασφαλές σύνολο υπό μελλοντικούς αποκλεισμούς· δεν εγγυάται φυσική επιστροφή, αποφυγή σύγκρουσης ή ασφάλεια υλικού.

| Ενότητα | Αντικείμενο |
|---|---|
| [Μαθηματικό πλαίσιο και αλγόριθμοι](REPOSITORY_GUIDE.md) | Σχεδιασμός βάσει ιστορικού, ακριβείς υπολογισμοί συνδεσιμότητας και προσεγγίσεις |
| [Αρχιτεκτονική ρομποτικής](SYSTEM_ARCHITECTURE.md) | Ερευνητική στοίβα και όρια διασύνδεσης ROS 2 / Nav2 |
| [Ερευνητικές συνεισφορές](AUTHENTIC_CONTRIBUTION_INDEX.md) | Τεκμήρια και εκκρεμή κριτήρια ανά συνεισφορά |
| [Δεδομένα και πειράματα](DATASET_EXECUTION_PROGRAM.md) | Καταγεγραμμένα δεδομένα τρίτων, προσομοιώσεις και εκκρεμής επαλήθευση |
| [Περιορισμοί](KNOWN_LIMITATIONS.md) | Όρια ισχύος των τεκμηρίων και ανοικτά ερωτήματα |

## Ενημέρωση τεκμηρίων — 16/12/2026

Η [επανάληψη του ελεγκτή C01](audits/C01_CONTROLLER_REPEAT_2026-12-16.md) κατέγραψε αποτυχημένη αποστολή στην κοινή πλατφόρμα προσομοίωσης TurtleBot3 (Nav2 status 6, error 105· τελικό σφάλμα θέσης 0,115835 m· μετατόπιση 0,617872 m). Η ικανοποίηση του χωριστού ορίου θέσης 0,15 m δεν συνεπάγεται ικανοποίηση της ενεργής ανοχής στόχου XY 0,10 m ούτε του κριτηρίου επιτυχίας της ενέργειας. Η συντηρητική προσαρμογή διαδρομής του PR #510 διατηρεί το αποτέλεσμα του αρχικού planner και αποτελεί υποψήφια διόρθωση, όχι αποδεκτό αποτέλεσμα αποστολής. Η επανάληψη C03 της 16/12 ήταν επιτυχής σε ευθεία διαδρομή με ταυτόσημα σημεία native/controller (0,550000 m)· δεν αποδεικνύει αιτιώδες όφελος σε διαδρομές με στροφές ούτε επιτυχία C01. Βλ. [καταγραφή τεκμηρίων C03](../evidence/c03_verified_live_repeat_2026-12-16.json). Δεν τεκμηριώνεται φυσική δοκιμή ή γενική εγγύηση ασφάλειας. [Έλεγχος τεκμηρίων και όρια](audits/AGENT_04_INITIAL_AUDIT_2026-12-16.md).

[Συνολικός τεχνικός και επιστημονικός έλεγχος DynNav C00–C27](audits/FULL_DYNNAV_AUDIT_2026-12-14.md) · [Μηχανολογικό CAD](../robots/mechanical/README.md) · [Dedicated ROS 2 stack](../scripts/dedicated_robot/README.md)

[Πρόγραμμα datasets C01–C27 — πραγματικές πηγές, εκτελέσεις, αποτελέσματα και εκκρεμότητες](DATASET_EXECUTION_PROGRAM.md)

**Panagiota Grosdouli** · [English](README.md) · [Επιστημονικό άρθρο IEEE](../paper/dynnav_r/main.tex) · [Οδηγός αποθετηρίου](REPOSITORY_GUIDE.md)

[![ROS 2](https://img.shields.io/badge/ROS_2-Jazzy-22314E)](../ros2_ws/src/dynnav_bringup/README.md)
[![CI](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/ci.yml/badge.svg)](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/ci.yml)
[![Documentation](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/documentation.yml/badge.svg)](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/documentation.yml)

Το DynNav μελετά αυτόνομη πλοήγηση υπό αβεβαιότητα, μεταβαλλόμενη τοπολογία και απώλεια δυνατότητας επιστροφής. Συνδυάζει σχεδιασμό διαδρομής, μηχανική μάθηση, αντίληψη, χαρτογράφηση, εποπτεία ασφάλειας και κατανεμημένη ρομποτική, με 26 καταχωρισμένες ερευνητικές συνεισφορές και μία θεωρητική πρόταση.

## C01 Atlas — native ROS 2 / Nav2 (14 Δεκεμβρίου 2026)

[![C01 native ROS 2](https://img.shields.io/badge/C01_native_ROS_2-10%2F10_action_checks_passed-22863a)](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49339670615)

Ο C01 ERGO ενσωματώθηκε στο main μέσω του [PR #424](https://github.com/panagiotagrosdouli/DynNav/pull/424) ως ανεξάρτητο C++ Nav2 GlobalPlanner. Χρησιμοποιεί τα υπάρχοντα βάρη του Atlas MLP (LILocBench, seed 11), με κύριο κριτήριο Manhattan και νευρωνική επίλυση ισοβαθμιών, καθώς και αντίστοιχο Manhattan baseline.

| Έλεγχος | Επαληθευμένο αποτέλεσμα |
|---|---|
| Native ROS 2 Jazzy build, plugin και regression tests | PASS — 30 tests, 0 σφάλματα, 0 αποτυχίες, 0 παραλείψεις |
| Πραγματικές κλήσεις ComputePathToPose σε συνθετικό πλέγμα 5 × 3 | PASS — 10/10, έξι έγκυρες διαδρομές και τέσσερις αναμενόμενες απορρίψεις |
| Ανεξάρτητη σύγκριση BFS | Και οι δύο planners: κόστος 6, 6, 0· επιβεβαιωμένη ταυτότητα στους καταγεγραμμένους ελέγχους |
| Πλήρες C01 Gazebo / SLAM / Nav2 | Εκκρεμεί επαλήθευση των επιμέρους C01 runs |
| Φυσικό ρομπότ | 0 επαληθευμένα trials |

[Πραγματική εκτέλεση CI](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49339670615) · [JSON και logs](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49339670615/artifacts/16784791163) · [Gazebo commissioning](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49339670692) · [Οδηγός ενσωμάτωσης](../contributions/01_learned_astar/NATIVE_NAV2_COMMISSIONING.md) · [Πρωτόκολλο φυσικού ρομπότ](../contributions/01_learned_astar/PHYSICAL_ROBOT_PROTOCOL.md).

Η δοκιμή Nav2 αφορά μόνο planning χωρίς ελεγκτή κίνησης. Δεν τεκμηριώνει φυσική πλοήγηση, υπεροχή χρόνου ή πιστοποίηση ασφάλειας. Το προηγούμενο αποτέλεσμα Atlas 8/8 waypoints αποτελεί ξεχωριστή δοκιμή Gazebo.

[Εκτελεσμένο συγκριτικό benchmark](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49342205127/artifacts/16783918277): 128 ζευγαρωμένα ερωτήματα σε δύο διαφορετικά πλέγματα (οι δύο αποθηκευμένοι χάρτες TurtleBot3 είναι ίδιοι), 1.536 χρονομετρημένες αναζητήσεις, όλες με επιτυχή έλεγχο BFS. Διάμεση διαφορά χρόνου learned−Manhattan +4,5185 μs στο TurtleBot3 και +9,1795 μs στο G1, μηδενική διάμεση διαφορά επεκτάσεων. Δεν τεκμηριώνεται πλεονέκτημα χρόνου.


**Νέα επαλήθευση shadow mode:** [Jazzy CI](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49344765007) — 30 native tests, 10 action checks, 3 costmap tests και πραγματική εκτέλεση του shadow client σε σταθερό συνθετικό πλέγμα. [Native Gazebo ERGO](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49339670692/artifacts/16786421757): αποτυχία lifecycle startup πριν από αποστολή στόχου, παρότι φορτώθηκε ο planner. [Ξεχωριστή επανάληψη Python FollowPath](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49343704651/artifacts/16785677194): νέα αποτυχία progress checker. Δεν τεκμηριώνεται επιτυχής πλήρης C01 πλοήγηση ή φυσική δοκιμή.

## Πραγματικές προσομοιώσεις ROS 2 Jazzy / Gazebo / RViz2

**Καταγραφές της πραγματικής οθόνης του προσομοιωτή, όχι τεχνητά animation ή γενικά βίντεο κίνησης.** Κάθε καταγραφή συνοδεύεται από το αντίστοιχο run, αποτέλεσμα αλγορίθμου και διαθέσιμα ROS δεδομένα. Το βίντεο δεν αποτελεί από μόνο του απόδειξη επιτυχούς πλοήγησης.

| Πείραμα | Μετρημένο αποτέλεσμα | Βίντεο και τεκμήρια |
|---|---|---|
| C03 — Belief-space A* σε ζωντανό SLAM | 30 επεκτάσεις, κόστος 12,6· μετατόπιση οδομετρίας 0,552 m, τελικό σφάλμα χάρτη 0,113 m. Το Nav2 επέστρεψε αποτυχία (status 6, error 105). | [Πραγματικό MP4 Gazebo + RViz2, GIF, ROS bag, JSON](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49329282324/artifacts/16776837270) |
| Κοινό TurtleBot3 baseline SLAM | Χάρτης 112 × 102 κελιών, ανάλυση 0,05 m· επιτυχής ετοιμότητα. Η ενέργεια Nav2 ολοκληρώθηκε, αλλά η μετατόπιση 0,264 m ήταν μικρότερη από το όριο 0,30 m. | [Πραγματικό MP4 Gazebo + RViz2, GIF, χάρτης, αναφορά](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49323193286/artifacts/16772723540) |
| C01 — Atlas ERGO checkpoint / FollowPath | Κόστος 10, 11 επεκτάσεις, μετατόπιση 0,543135 m, σφάλμα 0,118683 m· status 6, error 105, FAIL. | [Πραγματικό MP4, GIF, ROS bag, JSON](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49329282324/artifacts/16786100679) |
| C03 — επανάληψη | PASS: κόστος 14,08, 35 επεκτάσεις, μετατόπιση 0,446425 m, σφάλμα 0,099279 m· status 4, error 0. | [Επαληθευμένο βίντεο και bag](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49343704651/artifacts/16786556195) |
| C04 — μετάβαση και επιστροφή | PASS 2/2: μετατόπιση 0,449423 / 0,468676 m, σφάλματα 0,089691 / 0,019024 m· status 4, error 0 και στα δύο. | [Επαληθευμένο βίντεο και bag](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49343704651/artifacts/16787232764) |
| C07 | Προηγούμενη αποτυχία· η επανάληψη δεν έχει επαληθευτεί. | [Προηγούμενη εκτέλεση](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49329282324) |

Η κοινή πλατφόρμα TurtleBot3 διαφέρει από τα 26 ξεχωριστά μοντέλα SDF του στόλου. [Μεθοδολογία live Nav2](../scripts/live_nav2/README.md) · [Workflow](../.github/workflows/live-nav2-contributions.yml) · [Προηγούμενες αποτυχίες lifecycle](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49322112535).

## Αρχιτεκτονική ρομποτικού συστήματος

Το διάγραμμα αφορά την πιλοτική διασύνδεση και όχι πλήρη επικύρωση και των 26 contributions.

```mermaid
flowchart TD
    G[Gazebo Harmonic: φυσική και αισθητήρες] --> R[ROS 2 Jazzy: scan, odom, clock, TF]
    R --> S[SLAM Toolbox: ζωντανός χάρτης]
    S --> A[Ερευνητικοί αλγόριθμοι C01 C03 C04 C07]
    A --> N[Nav2 FollowPath]
    N --> G
    S --> V[RViz2: χάρτης και LiDAR]
    A --> V
    R --> B[ROS bag και μετρήσεις]
    V --> D[Πραγματική καταγραφή οθόνης]
```

Η διαδρομή του ερευνητικού αλγορίθμου αποστέλλεται στο Nav2 FollowPath. Το baseline Nav2 παρέχει την υποδομή ελέγχου· δεν αντικαθιστά αποτυχημένη ερευνητική διαδρομή. [Κώδικας](../scripts/live_nav2/mission.py) · [Ρυθμίσεις RViz2](../scripts/live_nav2/research.rviz) · [Καταγραφή](../scripts/live_nav2/record.sh).

## Ερευνητικές συνεισφορές C01–C26

Κάθε contribution έχει αναλυτικό αγγλικό και ελληνικό README με κώδικα, δεδομένα, πειράματα, αποτελέσματα, περιορισμούς και δικό του μοντέλο ρομπότ. Ο έλεγχος περιορισμένης αποστολής δεν ταυτίζεται με την ολοκληρωμένη διασύνδεση SLAM και Nav2.

| ID / ρομπότ | Ερευνητικό αντικείμενο | README | Προηγούμενη δοκιμή | Live SLAM + Nav2 |
|---|---|---|---|---|
| C01 · Atlas | Μαθησιακός A* | [EN](../contributions/01_learned_astar/README.md) · [GR](../contributions/01_learned_astar/README_GR.md) | Περιορισμένο PASS | [Executed — FAIL](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49329282324/artifacts/16786100679) |
| C02 · Sigma | Βαθμονόμηση αβεβαιότητας | [EN](../contributions/02_uncertainty_calibration/README.md) · [GR](../contributions/02_uncertainty_calibration/README_GR.md) | Περιορισμένο PASS | Δεν έχει επικυρωθεί |
| C03 · Aegis | Σχεδιασμός πεποίθησης και κινδύνου | [EN](../contributions/03_belief_risk_planning/README.md) · [GR](../contributions/03_belief_risk_planning/README_GR.md) | Περιορισμένο PASS | [Επανάληψη PASS](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49343704651/artifacts/16786556195) |
| C04 · Odysseus | Μη αναστρεψιμότητα και επιστροφή | [EN](../contributions/04_irreversibility_returnability/README.md) · [GR](../contributions/04_irreversibility_returnability/README_GR.md) | Περιορισμένο PASS | [Επανάληψη PASS 2/2](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49343704651/artifacts/16787232764) |
| C05 · Sentinel | Ασφαλής λειτουργία | [EN](../contributions/05_safe_mode_navigation/README.md) · [GR](../contributions/05_safe_mode_navigation/README_GR.md) | Περιορισμένο PASS | Δεν έχει επικυρωθεί |
| C06 · Relay | Ενέργεια και συνδεσιμότητα | [EN](../contributions/06_energy_connectivity/README.md) · [GR](../contributions/06_energy_connectivity/README_GR.md) | Περιορισμένο PASS | Δεν έχει επικυρωθεί |
| C07 · Scout | Επόμενη βέλτιστη θέα | [EN](../contributions/07_next_best_view/README.md) · [GR](../contributions/07_next_best_view/README_GR.md) | Περιορισμένο PASS | [Νέα δοκιμή](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49329282324) |
| C08 · Guardian | Ανίχνευση ανωμαλιών | [EN](../contributions/08_security_ids/README.md) · [GR](../contributions/08_security_ids/README_GR.md) | Περιορισμένο PASS | Δεν έχει επικυρωθεί |
| C09 · Convoy | Πλοήγηση πολλών ρομπότ | [EN](../contributions/09_multi_robot/README.md) · [GR](../contributions/09_multi_robot/README_GR.md) | Περιορισμένο PASS | Δεν έχει επικυρωθεί |
| C10 · Agora | Πλοήγηση με επίγνωση ανθρώπου | [EN](../contributions/10_human_language_ethics/README.md) · [GR](../contributions/10_human_language_ethics/README_GR.md) | Περιορισμένο PASS | Δεν έχει επικυρωθεί |
| C11 · Iris | Οπτικογλωσσική πλοήγηση | [EN](../contributions/11_vlm_navigation_agent/README.md) · [GR](../contributions/11_vlm_navigation_agent/README_GR.md) | Περιορισμένο PASS | Δεν έχει επικυρωθεί |
| C12 · Nimbus | Diffusion occupancy | [EN](../contributions/12_diffusion_occupancy/README.md) · [GR](../contributions/12_diffusion_occupancy/README_GR.md) | Περιορισμένο PASS | Δεν έχει επικυρωθεί |
| C13 · Orion | Λανθάνον μοντέλο κόσμου | [EN](../contributions/13_latent_world_model/README.md) · [GR](../contributions/13_latent_world_model/README_GR.md) | Περιορισμένο PASS | Δεν έχει επικυρωθεί |
| C14 · Socrates | Αιτιακή απόδοση κινδύνου | [EN](../contributions/14_causal_risk_attribution/README.md) · [GR](../contributions/14_causal_risk_attribution/README_GR.md) | Περιορισμένο PASS | Δεν έχει επικυρωθεί |
| C15 · Pulse | Νευρομορφική αντίληψη | [EN](../contributions/15_neuromorphic_sensing/README.md) · [GR](../contributions/15_neuromorphic_sensing/README_GR.md) | Περιορισμένο PASS | Δεν έχει επικυρωθεί |
| C16 · Federator | Ομοσπονδιακή μάθηση | [EN](../contributions/16_federated_nav_learning/README.md) · [GR](../contributions/16_federated_nav_learning/README_GR.md) | Περιορισμένο PASS | Δεν έχει επικυρωθεί |
| C17 · Cartographer | Σημασιολογικοί τοπολογικοί χάρτες | [EN](../contributions/17_topological_semantic_maps/README.md) · [GR](../contributions/17_topological_semantic_maps/README_GR.md) | Περιορισμένο PASS | Δεν έχει επικυρωθεί |
| C18 · Shield | Τυπικοί μηχανισμοί ασφάλειας | [EN](../contributions/18_formal_safety_shields/README.md) · [GR](../contributions/18_formal_safety_shields/README_GR.md) | Περιορισμένο PASS | Δεν έχει επικυρωθεί |
| C19 · Hermes | Σχεδιασμός αποστολής LLM | [EN](../contributions/19_llm_mission_planner/README.md) · [GR](../contributions/19_llm_mission_planner/README_GR.md) | Περιορισμένο PASS | Δεν έχει επικυρωθεί |
| C20 · Clarity | Πολυτροπικές εξηγήσεις αποτυχιών | [EN](../contributions/20_multimodal_failure_explainer/README.md) · [GR](../contributions/20_multimodal_failure_explainer/README_GR.md) | Περιορισμένο PASS | Δεν έχει επικυρωθεί |
| C21 · Pioneer | Πλοήγηση PPO | [EN](../contributions/21_ppo_navigation_agent/README.md) · [GR](../contributions/21_ppo_navigation_agent/README_GR.md) | Αποτυχία | Δεν έχει επικυρωθεί |
| C22 · Mentor | Curriculum RL | [EN](../contributions/22_curriculum_rl/README.md) · [GR](../contributions/22_curriculum_rl/README_GR.md) | Αποτυχία | Δεν έχει επικυρωθεί |
| C23 · Splat | Gaussian splatting | [EN](../contributions/23_gaussian_splatting_mapper/README.md) · [GR](../contributions/23_gaussian_splatting_mapper/README_GR.md) | Περιορισμένο PASS | Δεν έχει επικυρωθεί |
| C24 · Radiance | Αβεβαιότητα NeRF | [EN](../contributions/24_nerf_uncertainty/README.md) · [GR](../contributions/24_nerf_uncertainty/README_GR.md) | Περιορισμένο PASS | Δεν έχει επικυρωθεί |
| C25 · Resilient | Ανθεκτικότητα σε επιθέσεις | [EN](../contributions/25_adversarial_attack_simulator/README.md) · [GR](../contributions/25_adversarial_attack_simulator/README_GR.md) | Περιορισμένο PASS | Δεν έχει επικυρωθεί |
| C26 · Harmonia | Συναίνεση σμήνους | [EN](../contributions/26_swarm_consensus/README.md) · [GR](../contributions/26_swarm_consensus/README_GR.md) | Περιορισμένο PASS | Δεν έχει επικυρωθεί |

Το [C27 — Θεωρία ανάκαμψης](../contributions/27_Recoverability_Theory/README_GR.md) παραμένει θεωρητική πρόταση χωρίς καταχωρισμένο ανεξάρτητο πείραμα. Το [Hybrid A*](../contributions/hybrid_learned_astar/README.md) συνδέεται με το C01.

## Πειραματικά τεκμήρια και αναπαραγωγή

| Επίπεδο τεκμηρίωσης | Κατάσταση |
|---|---|
| Έλεγχος κίνησης 26 μοντέλων | 26/26 PASS, [μετρήσεις JSON](../robots/MEASURED_COMMISSIONING_2026-12-14.json) |
| Επαληθευμένες αρχικές εικόνες και ROS μηνύματα | 130 πρωτότυπα PNG, 27.054 μηνύματα ROS, [έκθεση επαλήθευσης](../robots/rendered_verification_49300308130.json) |
| Χωριστές περιορισμένες αποστολές | 24 επιτυχείς δοκιμές· αποτυχία αξιολόγησης πολιτικής C21 και C22, [μητρώο](research_tasks.json) |
| Ζωντανό SLAM / Nav2 | Τα αποτελέσματα των συγκεκριμένων runs παραπάνω, χωρίς πλήρη κάλυψη όλων των contributions |
| Φυσικά ρομπότ | Δεν έχουν πραγματοποιηθεί νέες φυσικές δοκιμές ή πιστοποίηση ασφάλειας |

Οι προηγούμενες καταγραφές κίνησης διατηρούνται στις επιμέρους συνεισφορές ως τεκμήρια commissioning. Το [ξεχωριστό αρχείο 26 καταγραφών καμερών](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49326842119/artifacts/16774624397) επαληθεύτηκε ως artifact, αλλά το βήμα δημοσίευσης απέτυχε. Δεν περιέχει πλήρεις αλγοριθμικές συνεδρίες Gazebo/RViz2.

[Αποτελέσματα Phase 2](PHASE2_RESULTS.md) · [Πρόοδος](RESEARCH_PROGRESS_MATRIX.md) · [Στόλος και μοντέλα SDF](../robots/README.md) · [RGB-D](../robots/rgbd/README.md) · [Χάρτης LiDAR](../robots/lidar/map.pcd) · [Αναπαραγωγή](REPRODUCIBILITY.md).

## Εκτέλεση του ρομποτικού συστήματος

Σε Ubuntu 24.04 με ROS 2 Jazzy, Gazebo Harmonic και Nav2, από τη ρίζα του αποθετηρίου:

```bash
source /opt/ros/jazzy/setup.bash
rosdep install --from-paths ros2_ws/src/dynnav_bringup ros2_ws/src/dynnav_nav2_cpp --ignore-src --rosdistro jazzy -r -y
colcon build --base-paths ros2_ws/src/dynnav_bringup ros2_ws/src/dynnav_nav2_cpp --packages-select dynnav_bringup dynnav_nav2_cpp
source install/setup.bash
ros2 launch dynnav_bringup dynnav_turtlebot3.launch.py slam:=True headless:=False use_rviz:=True planner:=baseline
```

Για τις καταγραφές των εξειδικευμένων αλγορίθμων χρησιμοποιείται το [workflow live Nav2](../.github/workflows/live-nav2-contributions.yml), που ορίζει απομονωμένο ROS domain, εξαρτήσεις και πραγματική εκτέλεση. Η baseline εκτέλεση δεν ισοδυναμεί με πείραμα του ερευνητικού αλγορίθμου.

## Επιστημονική βάση

Το βασικό ερευνητικό ερώτημα αφορά την πληροφορία δυνατότητας επιστροφής που περιέχει το ιστορικό εκτέλεσης. Η επαυξημένη κατάσταση είναι `(θέση, ιστορικό ενεργοποιημένων κινδύνων)`. Διατηρούνται παρακάτω οι επιστημονικές παραδοχές, τα ελεγχόμενα αποτελέσματα και τα αρνητικά ευρήματα της προηγούμενης τεκμηρίωσης.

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

Η authoritative provenance είναι στα [`paper/dynnav_r/evidence_manifest.json`](../paper/dynnav_r/evidence_manifest.json) και [`CLAIM_EVIDENCE_MATRIX.md`](../CLAIM_EVIDENCE_MATRIX.md).

## Paper

**When the Same Place Is Not the Same State: History-Conditioned Safe-Return Planning under Action-Triggered Topology Hazards**

Το contribution είναι σκόπιμα στενό: action-triggered degradation του return-connectivity, same-state/different-history aliasing, exact augmented-state planning, critical-cut approximation με καταγεγραμμένο adversarial boundary, held-out evaluation και ROS 2/Nav2 integration.

Δεν παρουσιάζονται ως novel τα generic recoverability, safe-return constraints, history-dependent costs ή decision-dependent uncertainty.

## Reviewer path

1. [`paper/dynnav_r/main.tex`](../paper/dynnav_r/main.tex) — το επιστημονικό argument και τα αποτελέσματα.
2. [`paper/dynnav_r/evidence_manifest.json`](../paper/dynnav_r/evidence_manifest.json) — provenance των runs/artifacts.
3. [`docs/REPOSITORY_GUIDE.md`](REPOSITORY_GUIDE.md) — canonical code/evidence map.
4. [`CLAIM_EVIDENCE_MATRIX.md`](../CLAIM_EVIDENCE_MATRIX.md) — τι υποστηρίζεται και τι όχι.
5. [`dynnav/commitment_hazard.py`](../dynnav/commitment_hazard.py) — history-trigger model.
6. [`dynnav/planners/commitment_aware_astar.py`](../dynnav/planners/commitment_aware_astar.py) — exact reference planner.
7. [`ros2_ws/src/dynnav_nav2_cpp`](../ros2_ws/src/dynnav_nav2_cpp) — C++ Nav2 planner.
8. [`ros2_ws/src/dynnav_nav2_benchmark`](../ros2_ws/src/dynnav_nav2_benchmark) — ROS/Gazebo validation.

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

Παλαιότερα top-level modules παραμένουν για compatibility και historical experiments. Δεν θεωρούνται όλα validated contributions. Η διάκριση υπάρχει στο [`docs/REPOSITORY_GUIDE.md`](REPOSITORY_GUIDE.md).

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

[Repository guide](REPOSITORY_GUIDE.md) · [Claims](../CLAIM_EVIDENCE_MATRIX.md) · [Protocol](research/EXPERIMENT_PROTOCOL_V3.md) · [Failure cases](research/FAILURE_CASES.md) · [Contributing](../CONTRIBUTING.md) · [Citation](../CITATION.cff) · [License](../LICENSE)




[Προηγούμενη έκδοση README](https://github.com/panagiotagrosdouli/DynNav/blob/cf2692c9c29716fe2b2269c34a413d9b1e8350a7/README_GR.md).
