# C01 · Μαθημένες ευρετικές για βέλτιστη αναζήτηση A*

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

[Πραγματική εκτέλεση CI](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49339670615) · [JSON και logs](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49339670615/artifacts/16784791163) · [Gazebo commissioning](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49339670692) · [Οδηγός ενσωμάτωσης](NATIVE_NAV2_COMMISSIONING.md) · [Πρωτόκολλο φυσικού ρομπότ](PHYSICAL_ROBOT_PROTOCOL.md).

Η δοκιμή Nav2 αφορά μόνο planning χωρίς ελεγκτή κίνησης. Δεν τεκμηριώνει φυσική πλοήγηση, υπεροχή χρόνου ή πιστοποίηση ασφάλειας. Το προηγούμενο αποτέλεσμα Atlas 8/8 waypoints αποτελεί ξεχωριστή δοκιμή Gazebo.

[Εκτελεσμένο συγκριτικό benchmark](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49342205127/artifacts/16783918277): 128 ζευγαρωμένα ερωτήματα σε δύο διαφορετικά πλέγματα (οι δύο αποθηκευμένοι χάρτες TurtleBot3 είναι ίδιοι), 1.536 χρονομετρημένες αναζητήσεις, όλες με επιτυχή έλεγχο BFS. Διάμεση διαφορά χρόνου learned−Manhattan +4,5185 μs στο TurtleBot3 και +9,1795 μs στο G1, μηδενική διάμεση διαφορά επεκτάσεων. Δεν τεκμηριώνεται πλεονέκτημα χρόνου.


**Νέα επαλήθευση shadow mode:** [Jazzy CI](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49344765007) — 30 native tests, 10 action checks, 3 costmap tests και πραγματική εκτέλεση του shadow client σε σταθερό συνθετικό πλέγμα. [Native Gazebo ERGO](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49339670692/artifacts/16786421757): αποτυχία lifecycle startup πριν από αποστολή στόχου, παρότι φορτώθηκε ο planner. [Ξεχωριστή επανάληψη Python FollowPath](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49343704651/artifacts/16785677194): νέα αποτυχία progress checker. Δεν τεκμηριώνεται επιτυχής πλήρης C01 πλοήγηση ή φυσική δοκιμή.

## Shadow planning με καταγραφή costmap

[Οδηγός commissioning](NATIVE_NAV2_COMMISSIONING.md) — καταγραφή του master costmap πριν και μετά τα αιτήματα σχεδιασμού, SHA-256 και ανεξάρτητος BFS. Η δοκιμή του shadow client σε απομονωμένο Jazzy πέρασε· δεν τεκμηριώνεται φυσική κίνηση ή ταυτότητα του εσωτερικού στιγμιοτύπου.

## Νευρωνική ευρετική σε πραγματικές σαρώσεις δύο χώρων

Νέα εκτελεσμένη [τεκμηρίωση](CROSS_SITE_NEURAL_EVIDENCE.md): 1.316 πραγματικές σαρώσεις Intel/MIT, 2.560 υπολογισμένες ετικέτες εκπαίδευσης, 96 παραγόμενα ερωτήματα αξιολόγησης. Η ανεξάρτητη νευρωνική ευρετική 11–16–16–1 ως κύριο κριτήριο έδωσε 32/96 μη βέλτιστες διαδρομές· ως δευτερεύον κριτήριο με Manhattan διατήρησε και τα 96 βέλτιστα κόστη BFS. Δεν εκτελέστηκε το αρχικό PyTorch δίκτυο ούτε φυσικό ρομπότ.

## Freiburg 079 και native benchmark

[Νέα διερευνητική μελέτη Freiburg](docs/FREIBURG079_RAW_POSE.md): 96 ερωτήματα, 1.152 αναζητήσεις, όλες με βέλτιστο κόστος και έγκυρη διαδρομή. Ευκλείδεια κατάταξη 10,32% λιγότερες επεκτάσεις έναντι ALT-16· learned 2,16% και 1,71%. Μη διορθωμένη τροχιά, όχι επιβεβαιωτική μελέτη. [Native benchmark Örebro](docs/NATIVE_OREBRO_BENCHMARK.md): δύο πραγματικές εκτελέσεις Node, οι κλασικές μέθοδοι ταχύτερες από τις νευρωνικές. [Σύνθεση τεσσάρων χώρων](docs/FOUR_SITE_SYNTHESIS.md), [βιβλιογραφική διαφοροποίηση](docs/PRIOR_ART_AUDIT.md).

## Πραγματικό πείραμα ROS 2 Jazzy / Gazebo / RViz2 / SLAM / Nav2

[Πραγματικό C01 Gazebo/RViz2 βίντεο και ROS bag](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49329282324/artifacts/16786100679): ακριβές κόστος Dijkstra 10, 11 επεκτάσεις, μετατόπιση 0,543135 m, τελικό σφάλμα 0,118683 m. Το Nav2 FollowPath απέτυχε (status 6, error 105, Failed to make progress). Αφορά την προγενέστερη Python Atlas/FollowPath ενσωμάτωση, όχι τη νέα πλήρη C++ δοκιμή. Η κοινή πλατφόρμα TurtleBot3 είναι διαφορετική από το μοντέλο του στόλου. [Μεθοδολογία](../../scripts/live_nav2/README.md) · [Τεκμήρια](../../docs/LIVE_NAV2_VIDEO_EVIDENCE.md).


## Καταγεγραμμένη κίνηση στο Gazebo · C01

![C01 Gazebo](robot/rendered.gif)

### Τι υλοποιήθηκε και τι μετρήθηκε — Atlas

| Στάδιο | Τεκμηρίωση |
|---|---|
| Μέθοδος | Βέλτιστος A* με μαθησιακή επίλυση ισοβαθμιών: εκπαίδευση MLP στο LILocBench, διατήρηση του παραδεκτού πρωτεύοντος κριτηρίου και έλεγχος κόστους με Dijkstra. |
| Εκτέλεση και αποτέλεσμα | 8/8 σημεία, σφάλμα 0,0574 m, κόστος 8, 12 επεκτάσεις, ένα batch 76 κελιών και 23 αναζητήσεις. Ο neural A* ήταν βραδύτερος του ALT και στους δύο χάρτες. |
| Περιορισμοί | Δεν τεκμηριώνεται πλεονέκτημα χρόνου ή φυσική πλοήγηση. |

**Αρχεία:** [κώδικας εκτέλεσης](../../scripts/research_missions/atlas_checkpoint.py) · [μετρήσεις](../../robots/atlas_run_49312365680.json) · [run 49312365680](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49312365680) · [SDF](robot/model.sdf) · [assets](assets/) · [code](code/) · [dataset](dataset/) · [docs](docs/) · [experiments](experiments/) · [models](models/) · [results](results/) · [tests](tests/).

**Δεδομένα και αναπαραγωγή:** [atlas.json](../../experiments/recorded_pilots/atlas.json) · [c01_c04_offline_intel_trials_2026-12-11.json](../../evidence/c01_c04_offline_intel_trials_2026-12-11.json) · [c01_c04_offline_mit_trials_2026-12-11.json](../../evidence/c01_c04_offline_mit_trials_2026-12-11.json). [Οδηγίες εκτέλεσης του στόλου](../../robots/README.md#run-one-or-more-robots) · [επαλήθευση καταγραφών](../../scripts/rendered_fleet/extract_verified.py). Το GIF είναι πέντε αυθεντικά καρέ από τον έλεγχο κίνησης, όχι βίντεο της χωριστής αλγοριθμικής αποστολής. Η πλήρης επικύρωση παραμένει ανοικτή.


Ανεξάρτητη επαλήθευση των 5 πρωτότυπων καρέ, των SHA-256 και των μηνυμάτων MCAP: [έκθεση επαλήθευσης στόλου](../../robots/rendered_verification_49300308130.json). Η καταγραφή δεν πιστοποιεί πλήρη ερευνητική αποστολή ή φυσικό ρομπότ.

Πέντε αυθεντικά καρέ από την κάμερα παρατήρησης. Ο έλεγχος κίνησης έδωσε scan × 28. Το κοινό αρχείο MCAP της ομάδας περιέχει 4015 μηνύματα. Η καταγραφή αφορά προσομοίωση και δεν πιστοποιεί την ερευνητική αποστολή.

[Καρέ](robot/rendered.png) · [Τροχιά](robot/rendered.csv) · [Μεταδεδομένα](robot/rendered.json) · [Αρχείο ROS](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49300308130/artifacts/16759591702)

[Νευρωνικό ERGO με 8/8 σημεία και τελικό σφάλμα 0,0574 m](../../robots/atlas_run_49312365680.json) · [Run 49312365680](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49312365680)

### Εκτελεσμένη ερευνητική αποστολή Gazebo — 2026-12-14

![Observed Gazebo mission](robot/native_mission_wheel_imu.svg)

**PASS** — 8/8 waypoints, ανεξάρτητο σφάλμα τελικής θέσης 0.061 m με αμετάβλητο όριο 0,250 m. Σύντηξη οδομετρίας και IMU και αναθεωρημένος ελεγκτής· η προηγούμενη αποτυχία διατηρείται.

[Μετρημένα αποτελέσματα](robot/native_mission_wheel_imu.json) · [ROS 2/Gazebo run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49299735764)


### Πραγματική λήψη Gazebo Harmonic και ROS bag — 14/12/2026

![Εικόνα του Atlas από τον πραγματικό renderer Gazebo](robot/gazebo_scene.png)

**PASS — έλεγχος rendering και αισθητήρων.** Αισθητήρες: scan: 27 μηνύματα κατά τον έλεγχο κίνησης. ROS bag MCAP: 2739 μηνύματα για την ομάδα. Το PNG προέρχεται από ανεξάρτητη κάμερα παρατήρησης του simulator και επαληθεύτηκε με SHA-256. Δεν είναι φωτογραφία φυσικού ρομπότ ούτε απόδειξη πλήρους αυτόνομης αποστολής.

[Τεκμηρίωση PNG και αισθητήρων](robot/gazebo_rendered_evidence.json) · [ROS bag και πλήρη αρχεία](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49299634657/artifacts/16759785742)


## Το ερευνητικό ρομπότ Atlas (C01)

![Σχεδιαστικό διάγραμμα του Atlas](robot/overview.svg)

**Αποστολή-στόχος:** Επιλέγει διαδρομή με learned A* σε λαβύρινθο. Αισθητήρες: imu, lidar. Ξεχωριστό μοντέλο Gazebo και ROS 2 topics `/model/c01/...`.

[Μοντέλο, λειτουργία και όρια](robot/README.md) · [SDF](robot/model.sdf) · [ROS 2/Gazebo εκτέλεση και τροχιές](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/research-robot-fleet.yml).

Η εικόνα είναι σχεδιαστική απεικόνιση. Ο αρχικός έλεγχος εκτελεί κίνηση και καταγράφει πραγματικά μηνύματα του simulator· δεν πιστοποιεί την αποστολή-στόχο ούτε φυσικό ρομπότ.

### Μετρημένη εκτέλεση ROS 2 / Gazebo — 14/12/2026

![Μετρημένη τροχιά και ταχύτητα Atlas](robot/measured_commissioning.svg)

**PASS — έλεγχος κίνησης:** μετατόπιση 0.470 m, 101 δείγματα θέσης, 101 μηνύματα οδομετρίας και 107 IMU. Πρόκειται για πραγματική εκτέλεση προσομοίωσης, όχι καταγραφή φυσικού ρομπότ. Ο έλεγχος κίνησης δεν πιστοποιεί την ερευνητική αποστολή.

[Μετρήσεις JSON](robot/measured_commissioning.json) · [Ακατέργαστα αρχεία εκτέλεσης](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965/artifacts/16753839005)

![Σχεδιασμένη και μετρημένη τροχιά αποστολής](robot/native_mission_observed.svg)

**Αποστολή αλγορίθμου: FAIL.** Τελικά waypoints 8/8 κατά την οδομετρία, ανεξάρτητο σφάλμα 0.267 m (όριο 0.250 m). [Αποτελέσματα](robot/native_mission_observed.json).



[English](README.md) · [Οδηγός δημοσίευσης](docs/PUBLICATION_GUIDE.md) · [Πλήρης μελέτη](PAPER_HEADROOM_STUDY_2026-12-12.md) · [Απογραφή αρχείων](docs/file_inventory_2026-12-12.json)

**Κατάσταση:** διερευνητικό ερευνητικό πρωτότυπο. Πειράματα offline σε χάρτες πραγματικών καταγραφών LiDAR, χωρίς επαληθευμένες φυσικές δοκιμές C01, τεκμηριωμένο πλεονέκτημα χρόνου των νέων μεθόδων ή επιτυχές τρέχον CI. Δεν είναι ακόμη έτοιμο για υποβολή.

## Αυτόνομος planner και επιλεκτική μάθηση

[Oracle-free planner](docs/ORACLE_FREE_PLANNER.md): 331.776 εξαντλητικοί έλεγχοι σε Node 22.16.0, χωρίς παραβιάσεις, και 576 αναζητήσεις στο Örebro με αποθηκευμένες διαδρομές. [Query gate](docs/OREBRO_QUERY_GATE.md): δεν ενεργοποίησε το νευρωνικό μοντέλο στα 96 ήδη εκτεθειμένα ερωτήματα. [Πρωτόκολλο](docs/CONFIRMATORY_PROTOCOL_DRAFT.md), [σύγκριση Neural A*](docs/NEURAL_ASTAR_COMPARATOR.md), [προσχέδιο paper](docs/MANUSCRIPT_DRAFT.md).

## Νέα αξιολόγηση: Örebro

[Πειραματική μελέτη και αναπαραγωγή](docs/OREBRO_EXTERNAL_PILOT.md): 96 ερωτήματα, 12 στόχοι, 1.152 αναζητήσεις με παγωμένα μοντέλα Intel και MIT. Όλα τα κόστη συμφωνούν με BFS. Μείωση επεκτάσεων έναντι ALT-16: 7,01% και 8,72%, έναντι 10,05% της ευκλείδειας κατάταξης. Διερευνητική αξιολόγηση ενός επιπλέον χώρου, όχι επιβεβαιωτική μελέτη ή μέτρηση επιτάχυνσης.

## Νέα εκτέλεση: plateau-aware κατάταξη με επιλεκτική αξιολόγηση

[Πλήρης νέα μελέτη](PLATEAU_RANKING_STUDY_2026-12-12.md): έξι εκπαιδευμένα MLP, περιορισμένη μαθησιακή κατάταξη, επιλεκτική αξιολόγηση, έξι απλές κλασικές στρατηγικές και τυχαιοποιημένες μετρήσεις θερμής εκτέλεσης. 16.416 επαναλαμβανόμενες αναζητήσεις στους ίδιους 144 στόχους-αφετηρίες και 72.768 χωριστές συνθετικές δοκιμές. Επαληθεύτηκαν κόστη και διαδρομές στη μνήμη. Μείωση κλήσεων μοντέλου 41–57%, αλλά ο κλασικός ALT παραμένει ταχύτερος και οι φθηνές κλασικές κατατάξεις υπερέχουν σε όλες τις έξι συγκρίσεις. Δεν υπάρχουν νέοι ανεξάρτητοι χώροι, φυσικές δοκιμές ή τεκμηριωμένο πλεονέκτημα μάθησης.

## Ερευνητικό ερώτημα

Πότε προσφέρει η μαθησιακή κατάταξη ισοβαθμιών πρόσθετο όφελος έναντι ισχυρών κλασικών ευρετικών A*, που δικαιολογεί το υπολογιστικό της κόστος χωρίς απώλεια βελτιστότητας σε σταθερό πλέγμα;

Διατηρείται συνεπής κύρια προτεραιότητα `g + h` και η μάθηση χρησιμοποιείται μόνο ως δευτερεύουσα κατάταξη. Ο διαγνωστικός oracle μετρά το μέγιστο περιθώριο μείωσης επεκτάσεων. ALT, μαθησιακές ευρετικές και tie-breaking έχουν ήδη μελετηθεί· η πρωτοτυπία της συγκεκριμένης διαγνωστικής μελέτης παραμένει υπό έλεγχο.

## Κύρια αποτελέσματα

1.316 πραγματικές προεπεξεργασμένες σαρώσεις Intel/MIT, 144 παραγόμενα ερωτήματα (72 ανά χώρο), τέσσερα μεγέθη landmarks και τέσσερις κανόνες ισοβαθμίας. Όλες οι 2.304 αναζητήσεις συμφωνούν με BFS ως προς το κόστος. Οι 576 έλεγχοι oracle συμφωνούν με το αναλυτικό κατώτατο όριο. Τα ερωτήματα έχουν ήδη εκτεθεί και δεν είναι φυσικές διαδρομές ρομπότ.

| ALT-8, μέσες επεκτάσεις | MIT CSAIL | Intel Lab |
|---|---:|---:|
| Κλασικό tie-breaking | 295,33 | 116,29 |
| Νευρωνικό tie-breaking | 373,00 | 134,86 |
| Υπολειμματική παλινδρόμηση (προηγούμενη μελέτη) | 300,96 | 108,94 |
| Διαγνωστικός oracle | 227,97 | 88,71 |

Μέγιστο συνολικό περιθώριο μείωσης επεκτάσεων 22,81% (MIT) και 23,72% (Intel). Δεν τεκμηριώνεται μεταφέρσιμο πλεονέκτημα μάθησης έναντι ALT. Ο oracle χρησιμοποιεί πλήρη πληροφορία BFS και δεν αποτελεί υλοποιήσιμη ευρετική online. Μείωση επεκτάσεων δεν συνεπάγεται μικρότερο χρόνο.

## Αναπαραγωγή

Από τον παρόντα φάκελο, με Node.js:

```bash
node experiments/verify_paper_evidence.mjs results --self-test
```

Ο έλεγχος επαληθεύει τα αποθηκευμένα αποτελέσματα χωρίς λήψη δεδομένων. Η συνάρτηση εκτελέστηκε σε απομονωμένο περιβάλλον JavaScript: 2.304 εγγραφές αναζητήσεων, 576 εγγραφές πολιτικής και απόρριψη πέντε αλλοιωμένων αναφορών. Η ανεξάρτητη εκτέλεση του CLI εκκρεμεί. [Αναφορά ακεραιότητας](results/paper_evidence_integrity_2026-12-12.json).

Για πλήρη αναπαραγωγή: [προέλευση δεδομένων](SOURCE_REPLAY_VERIFICATION_2026-12-10.md), [εντολές πειραμάτων](PAPER_HEADROOM_STUDY_2026-12-12.md#reproduction-and-ci), [ξεχωριστό πείραμα PyTorch](NATIVE_PYTORCH_CROSS_SITE_2026-12-10.md).

## Δομή

| Φάκελος | Χρήση |
|---|---|
| [docs/](docs/) | Οδηγός δημοσίευσης, απογραφή, σημειώσεις |
| [code/](code/) | Μοντέλα και ιστορικές υλοποιήσεις |
| [experiments/](experiments/) | Εκτέλεση, αξιολόγηση και έλεγχοι |
| [results/](results/) | Αποτελέσματα, βάρη, στατιστική |
| [models/](models/) | Checkpoints και τεκμήρια εκπαίδευσης |
| [tests/](tests/) | Δοκιμές λογισμικού |
| [assets/](assets/) | Διαγράμματα |

## Περαιτέρω μελέτη και όρια

[14 ερευνητικά ερωτήματα](RESEARCH_DOSSIER_2026-12-12.md) · [LILocBench](REAL_DATA_PROTOCOL.md) · [IntelX](AUTHENTIC_INTELX_SPATIAL_HOLDOUT.md) · [ROS replay](REAL_ROS2_EXECUTION_REPORT.md) · [Προσομοίωση κλειστού βρόχου](ROS2_CLOSED_LOOP_EVIDENCE.md) · [Πρωτόκολλο φυσικού ρομπότ](PHYSICAL_ROBOT_PROTOCOL.md) · [Ιστορικό πλήρες ελληνικό README](https://github.com/panagiotagrosdouli/DynNav/blob/28ccb12b79b71cf1bf22dbbcd31eb9f6aed4aa72/contributions/01_learned_astar/README_GR.md).

Για υποβολή απαιτούνται ανεξάρτητοι χώροι, πλήρης βιβλιογραφική σύγκριση, κλειδωμένο πρωτόκολλο, σύγκριση plateau ranking, πραγματικοί χρόνοι εκτέλεσης, ανεξάρτητη αναπαραγωγή και αποκατάσταση CI ([#298](https://github.com/panagiotagrosdouli/DynNav/issues/298)). Δεν διαγράφηκαν αρχεία. Αναλυτικές προτεραιότητες στον [οδηγό δημοσίευσης](docs/PUBLICATION_GUIDE.md).

## Αρχική αποτίμηση, 10 Δεκεμβρίου 2026

Σύγκριση νευρωνικής εκτίμησης υπολειπόμενου κόστους με Manhattan A* και Dijkstra.

Επαληθευμένη offline αξιολόγηση: 36 γραμμές μεθόδων σε παραγόμενα ερωτήματα στον πραγματικό χάρτη LILocBench· φορτώθηκε checkpoint, χωρίς αποδεδειγμένο πλεονέκτημα αποδοτικότητας. Το ROS replay Dingo είναι χωριστός έλεγχος.

Εκπαίδευση σε ανεξάρτητους πραγματικούς χάρτες· αξιολόγηση σε διαφορετικούς χώρους, βέλτιστο κόστος, επεκτάσεις και χρόνο.

[C01 πειραματικά όρια και εκκρεμείς έλεγχοι](../../docs/RESEARCH_PROGRESS_MATRIX.md#c01)

[Αποτελέσματα αποστολής και πειραματικά όρια](../../docs/PHASE2_RESULTS.md)
