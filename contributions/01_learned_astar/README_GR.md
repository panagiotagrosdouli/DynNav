<h1 align="center">Atlas · C01</h1>
<p align="center"><strong>Μηχανική μάθηση για βέλτιστη αναζήτηση A*</strong></p>
<p align="center">DynNav · Panagiota Grosdouli</p>
<p align="center"><a href="README.md">English</a> · <a href="../../README.md">DynNav</a> · <a href="robot/README.md">Atlas</a> · <a href="RESEARCH_RECORD_GR.md">Research record</a></p>

<p align="center"><img src="robot/research_video.gif" width="720" alt="Recorded C01 Gazebo experiment"></p>

*Καταγραφή προσομοίωσης· η εκτέλεση δεν πιστοποιεί την αποτελεσματικότητα του αλγορίθμου.* [Video provenance](robot/research_video.json)

<!-- replicated-study:start -->
**Επαναληπτική δοκιμή σε προσομοίωση: υποστηρίζεται.** Η εκπαιδευμένη ευρετική αναπτύσσει λιγότερους κόμβους από την ακριβή ευρετική Manhattan σε άγνωστους τυχαίους χάρτες.

Κόμβοι που αναπτύχθηκαν ως προς το A* με Manhattan (καλύτερο το μικρότερο): 0,914 έναντι 1 για τη μέθοδο αναφοράς (A* με Manhattan)· διαφορά -0,0859 [-0,12 έως -0,0535], ΔΕ 95%, 300 ζευγαρωτές δοκιμές. [Πρωτόκολλο, όρια και όλα τα αποτελέσματα](../../research_experiments/replicated/README.md).
<!-- replicated-study:end -->

## Επισκόπηση

Η C01 εξετάζει εάν η μαθημένη κατάταξη μπορεί να βελτιώσει την αναζήτηση A* χωρίς να μεταβάλλει το πρωτεύον κριτήριο βελτιστότητας. Ο ERGO χρησιμοποιεί Manhattan ως βασική ευρετική και νευρωνική πρόβλεψη για επίλυση ισοβαθμιών.

## Μέθοδος

$$f(n)=g(n)+h_{\mathrm{Manhattan}}(n)$$

Η προτεραιότητα αναζήτησης είναι λεξικογραφική: $(f(n),s_\theta(n))$, όπου η μαθημένη βαθμολογία χρησιμοποιείται αποκλειστικά για την επίλυση ισοβαθμιών. Η βελτιστότητα προϋποθέτει το κατάλληλο μοντέλο κόστους και ορθή υλοποίηση A*.

```mermaid
flowchart LR
 A[Occupancy grid] --> B[Classical A* priority]
 A --> C[Learned score]
 B --> D[Tie-breaking]
 C --> D
 D --> E[Path]
 E --> F[ROS 2 execution]
```

## Ρομποτική πλατφόρμα

| Atlas | Μετρημένη τροχιά |
|:---:|:---:|
| ![Atlas schematic](robot/overview.svg) | ![Gazebo trajectory](robot/native_mission_wheel_imu.svg) |

[Platform specification](robot/README.md) · [Native Nav2 integration](NATIVE_NAV2_COMMISSIONING.md)

## Πειραματικά αποτελέσματα

Η αποστολή Atlas σε γνωστό χάρτη και η ενσωμάτωση TurtleBot3 αποτελούν διαφορετικές πειραματικές διατάξεις. Νεότερη σύντομη αποστολή Atlas με SLAM/Nav2 ανέφερε τελικό σφάλμα στον χάρτη 0,084577 m. Η εργασία CI ακυρώθηκε κατά τον τερματισμό της καταγραφής, επομένως δεν υπάρχει πλήρης καταγραφή ή ανεξάρτητη αξιολόγηση της πραγματικής θέσης στον προσομοιωτή. [Τεκμήρια αποστολής](../../scripts/dedicated_robot/README.md#observed-dedicated-closed-loop-missions-with-1080-ray-lidar).

| Έλεγχος | Αποτέλεσμα |
|---|---|
| Native ROS 2 regression | 30 επιτυχείς έλεγχοι |
| ComputePathToPose | 10/10 έλεγχοι ενεργειών |
| Atlas known-map mission | 8/8 σημεία πορείας · τελικό σφάλμα 0,057413 m |
| Shared TurtleBot3 repeat, 16 Dec 2026 | Αποτυχία ενέργειας · τελικό σφάλμα 0,115835 m |
| Φυσικές δοκιμές C01 | 0 |

[Atlas report](../../robots/atlas_run_49312365680.json) · [Native CI](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49339670615) · [Failed repeat audit](../../docs/audits/C01_CONTROLLER_REPEAT_2026-12-16.md)

Δεν τεκμηριώνεται γενικό πλεονέκτημα χρόνου ή φυσική επικύρωση.

## Δεδομένα και αναπαραγωγή

[Dataset](dataset/README.md) · [LILocBench](https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/) · [Recorded transfer report](../../experiments/recorded_pilots/transfer.json) · [Physical validation protocol](PHYSICAL_ROBOT_PROTOCOL.md)

Αναλυτικές εντολές, βιβλιογραφία, συγκρίσεις και αρνητικά αποτελέσματα: [Research record](RESEARCH_RECORD_GR.md).

## Ιστορικός έλεγχος — 2026-12-10

Σύγκριση νευρωνικής εκτίμησης υπολειπόμενου κόστους με Manhattan A* και Dijkstra.

Επαληθευμένη offline αξιολόγηση: 36 γραμμές μεθόδων σε παραγόμενα ερωτήματα στον πραγματικό χάρτη LILocBench· φορτώθηκε checkpoint, χωρίς αποδεδειγμένο πλεονέκτημα αποδοτικότητας. Το ROS replay Dingo είναι χωριστός έλεγχος.

Εκπαίδευση σε ανεξάρτητους πραγματικούς χάρτες· αξιολόγηση σε διαφορετικούς χώρους, βέλτιστο κόστος, επεκτάσεις και χρόνο.

---

## Navigation

- [DynNav project root](../../README.md)
- [Parent directory guide](README.md)
