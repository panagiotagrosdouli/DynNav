<h1 align="center">DynNav</h1>
<p align="center"><strong>Αυτόνομη πλοήγηση βάσει ιστορικού</strong></p>
<p align="center">Panagiota Grosdouli</p>
<p align="center">
<a href="https://dyn-nav.vercel.app">Project Page</a> ·
<a href="paper/dynnav_r/README.md">Manuscript</a> ·
<a href="contributions/README_GR.md">Research</a> ·
<a href="docs/REPOSITORY_GUIDE.md">Documentation</a> ·
<a href="README.md">English</a>
</p>
<p align="center">
<a href="https://github.com/panagiotagrosdouli/DynNav/actions/workflows/ci.yml"><img src="https://github.com/panagiotagrosdouli/DynNav/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
<img src="https://img.shields.io/badge/ROS_2-Jazzy-22314E" alt="ROS 2 Jazzy">
<img src="https://img.shields.io/badge/License-Apache--2.0-blue" alt="Apache 2.0">
</p>

## Γρήγορη πλοήγηση

| Θέλω να… | Ξεκίνα από |
|---|---|
| Εκτελέσω τα Python πειράματα | [Οδηγό αποθετηρίου](docs/REPOSITORY_GUIDE.md) |
| Δω το διαδραστικό εργαστήριο | [Streamlit dashboard](app/README.md) |
| Κατανοήσω την κεντρική συνεισφορά | [CORE_CONTRIBUTION.md](CORE_CONTRIBUTION.md) |
| Ελέγξω τα τεκμήρια | [Πίνακα ισχυρισμών–τεκμηρίων](CLAIM_EVIDENCE_MATRIX.md) |
| Δω τι δεν ισχύει ή δεν δοκιμάστηκε | [Γνωστούς περιορισμούς](docs/KNOWN_LIMITATIONS.md) |
| Χρησιμοποιήσω τον planner του Nav2 για πόρτες που κλείνουν | [Οδηγός για πόρτες](docs/DOORS.md) |
| Εκτελέσω ROS 2 / Nav2 | [Τεκμηρίωση ROS 2](docs/RESEARCH_RECORD_GR.md#ros-2-jazzy--nav2) |

## Ερευνητικά αποτελέσματα

Μπορεί ένα ρομπότ να φτάσει στον στόχο του χωρίς να χάσει τη δυνατότητα επιστροφής;

| Ερώτημα (προσομοίωση, πρωτόκολλο ορισμένο εκ των προτέρων) | Αποτέλεσμα |
|---|---|
| Είναι ποτέ βέλτιστος ένας αλγόριθμος χωρίς ιστορικό; | Ναι, όταν κίνδυνοι που μόνοι τους είναι ακίνδυνοι δεν μπορούν μαζί να κόψουν την επιστροφή (απόδειξη) |
| Βοηθά να χρεώνεται η κίνηση που ενεργοποιεί τον κίνδυνο; | Ναι: +0,041 πιθανότητα επιστροφής σε 800 κτίρια |
| Προσθέτει κάτι η μνήμη του ιστορικού; | +0,011: πραγματικό, αλλά κάτω από το 0,02 που ορίστηκε ως χρήσιμο |
| Σε πέντε δημοσιευμένους χάρτες; | Καμία διαφορά σε 1.000 αποστολές |
| Προβλέπει το μοντέλο τι γίνεται στο Gazebo; | Ναι: 300 από 300 επεισόδια (96 διαφορετικές οδηγήσεις) |

[Paper](paper/hazard_interaction/README.md) · [πειράματα και όρια](research_experiments/interaction/README.md). Διορθώνει το [προηγούμενο κείμενο](paper/dynnav_r/README.md), που θεώρησε τη μείωση αποτυχιών κατά 10,5% σε 96 σενάρια ως ένδειξη ότι χρειάζεται ιστορικό: και στα 96 είναι βέλτιστος ένας αλγόριθμος χωρίς ιστορικό. Τα αποτελέσματα προέρχονται από συνθετικά πειράματα και δεν αποτελούν δοκιμές φυσικού εξοπλισμού ή ανεξάρτητη επανάληψη. Ο κατάλογος περιλαμβάνει 27 καταχωρισμένες κατευθύνσεις: 26 υπολογιστικές συνεισφορές και τη θεωρητική πρόταση C27.

## Ρομποτικές επιδείξεις

| Atlas · C01 | Odysseus · C04 | Sentinel · C05 |
|:---:|:---:|:---:|
| ![Atlas Gazebo](contributions/01_learned_astar/robot/rendered.gif) | ![Odysseus Gazebo](contributions/04_irreversibility_returnability/robot/rendered.gif) | ![Sentinel Gazebo](contributions/05_safe_mode_navigation/robot/rendered.gif) |
| [Σχεδιασμός](contributions/01_learned_astar/) | [Επιστροφή](contributions/04_irreversibility_returnability/) | [Εποπτεία](contributions/05_safe_mode_navigation/) |

*Αυθεντικά καρέ ελέγχου κίνησης στο Gazebo, όχι φυσικές δοκιμές ή πλήρεις αλγοριθμικές αποστολές.*

## Επισκόπηση

Η αυτόνομη πλοήγηση αποκτά ιδιαίτερη πολυπλοκότητα όταν οι ενέργειες του ρομπότ μεταβάλλουν τη μελλοντική διαθεσιμότητα των διαδρομών επιστροφής. Δύο τροχιές που καταλήγουν στην ίδια θέση μπορούν να αντιστοιχούν σε διαφορετική πιθανότητα επιστροφής. Το DynNav διερευνά αυτή την εξάρτηση από το ιστορικό με στοχαστική συνδεσιμότητα γράφων και αναζήτηση σε επαυξημένο χώρο καταστάσεων.

## 1. Μαθηματική διατύπωση

Για κατάσταση $z=(x,H)$, θέση $x$, ιστορικό ενεργοποιημένων κινδύνων $H$, ασφαλές σύνολο $S$ και μελλοντική πραγμάτωση γράφου $G_\omega$:

$$R(x,H)=\Pr(x\leadsto S\text{ in }G_\omega\mid H).$$

Το κόστος μετάβασης διατυπώνεται ως

$$c(z,z')=d+\lambda(1-R(z')).$$

Η επιστημονική συνεισφορά αφορά τις συνθήκες υπό τις οποίες το ιστορικό είναι αναγκαίο για τη λήψη αποφάσεων, όχι την πρωτοτυπία του A* ή της επαύξησης κατάστασης. Η πιθανότητα επιστροφής βάσει μοντέλου δεν αποτελεί εγγύηση φυσικής ασφάλειας. [Αναλυτική διατύπωση](CORE_CONTRIBUTION.md).

## 2. Αρχιτεκτονική

```mermaid
flowchart LR
 A[Ενέργεια] --> B[Ιστορικό κινδύνων]
 B --> C[Στοχαστικός γράφος]
 C --> D[Εκτίμηση επιστροφής]
 D --> E[Σχεδιαστής διαδρομής]
 E --> F[ROS 2 / Nav2]
 F --> A
```

| Επίπεδο | Υλοποίηση |
|---|---|
| Μοντέλο κινδύνων | [Commitment hazard](dynnav/commitment_hazard.py) |
| Ακριβής αναζήτηση | [History-aware A*](dynnav/planners/commitment_aware_astar.py) |
| Προσεγγιστική αναζήτηση | [Critical-cut planner](dynnav/planners/commitment_cut_astar.py) |
| Μείωση χώρου καταστάσεων | [Closure-event quotient](dynnav/planners/compressed_commitment_astar.py) |
| Ανθεκτικός σχεδιασμός | [Robust planner](dynnav/planners/robust_commitment_astar.py) |

## 3. Ερευνητικό πρόγραμμα

| Σχεδιασμός | Δυνατότητα επιστροφής | Ενεργή αντίληψη |
|---|---|---|
| [C01 · Atlas](contributions/01_learned_astar/README_GR.md) | [C04 · Odysseus](contributions/04_irreversibility_returnability/README_GR.md) | [C07 · Scout](contributions/07_next_best_view/README_GR.md) |

[26 καταχωρισμένες συνεισφορές και θεωρητική πρόταση C27](contributions/README_GR.md) · [Στόλος προσομοιωμένων ρομπότ](robots/README.md).

## 4. Πειραματική τεκμηρίωση

| Πείραμα | Καταγεγραμμένο αποτέλεσμα |
|---|---|
| [Odysseus · C04](contributions/04_irreversibility_returnability/) | 10 σημεία, τελικό σφάλμα 0,0543 m |
| [Sentinel · C05](contributions/05_safe_mode_navigation/) | 167 σαρώσεις, ελάχιστη συντηρητική απόσταση 0,3172 m |

| Odysseus | Sentinel |
|:---:|:---:|
| ![Odysseus measured trajectory](contributions/04_irreversibility_returnability/robot/native_mission_wheel_imu.svg) | ![Sentinel LiDAR mission](contributions/05_safe_mode_navigation/robot/lidar_safety_mission.svg) |

Μετρήσεις συγκεκριμένων σεναρίων προσομοίωσης.

| Κατηγορία | Επιστημονικό όριο |
|---|---|
| Μαθηματική ανάλυση | Ισχύς υπό δηλωμένες υποθέσεις |
| Συνθετικά πειράματα | Ελεγχόμενες περιπτώσεις |
| Καταγραφές αισθητήρων | Αξιολόγηση εκτός σύνδεσης |
| Gazebo / ROS 2 | Προσομοιωμένη εκτέλεση συγκεκριμένων σεναρίων |
| Φυσική επικύρωση | Απαιτεί χωριστές δοκιμές υλικού |

Η [επαναληπτική μελέτη των C01–C26](research_experiments/replicated/README.md) ελέγχει μία καταχωρισμένη υπόθεση ανά συνεισφορά σε 5.922 ζευγαρωτές προσομοιωμένες δοκιμές: 23 υποστηρίζονται και τρεις δεν αποδείχθηκαν (C04, C22, C24). Μια [νέα μελέτη](research_experiments/followup/README.md) δοκίμασε μία νέα ιδέα για καθεμία σε αχρησιμοποίητα δεδομένα: υποστηρίζεται για τα C22 και C24, και για το C04 υποστηρίζεται αλλά με κέρδος πολύ μικρό για να έχει σημασία. Μια [δεύτερη μελέτη για το C11](research_experiments/followup/README.md#c11-room-check) μείωσε τα λάθος δωμάτια που γίνονται δεκτά από 68% σε 2%, αλλά απορρίπτει και περισσότερα σωστά, οπότε το συνολικό κέρδος είναι πολύ μικρό.

Κάθε ρομπότ έχει μία [καταγεγραμμένη αποστολή στο Gazebo](contributions/README.md). Κάθε ρομπότ την [επανέλαβε δέκα φορές](results/mission_repeats/RESULTS.md) σε καθαρό μηχάνημα, και ολοκληρώθηκαν και οι 270 αποστολές. Κάθε αποστολή έχει μία σταθερή σκηνή.

Σε πολλές από αυτές το ρομπότ μόνο παρατηρεί. Γι' αυτό 19 ρομπότ [οδηγούν και με τον δικό τους αλγόριθμο](results/closed_loop/RESULTS.md), σε 20 σκηνές Gazebo το καθένα, απέναντι σε μια απλή εναλλακτική. Οι σκηνές περιέχουν το πρόβλημα για το οποίο φτιάχτηκε ο αλγόριθμος. Δώδεκα είναι καλύτεροι από την απλή εναλλακτική. Απέναντι σε [μια απλή μέθοδο που κοιτάζει το πρόβλημα](results/closed_loop_strong/README.md), μόνο το C19 τα καταφέρνει ακόμη συχνότερα.

[Πίνακας ισχυρισμών και τεκμηρίων](CLAIM_EVIDENCE_MATRIX.md) · [Αναλυτικές μετρήσεις και αρνητικά αποτελέσματα](docs/RESEARCH_RECORD_GR.md).

## 5. Αναπαραγωγή

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev,researcher,dashboard]"
pytest -q
streamlit run app/dashboard.py
```

[Ποιον planner να διαλέξω](docs/PLANNERS.md) · [ROS 2 και Gazebo](docs/ROS2_GUIDE.md) · [Κατάλογος συνεισφορών](docs/CONTRIBUTION_CATALOGUE.md) · [Αν κάτι δεν ξεκινά](docs/TROUBLESHOOTING.md)

[Οδηγός αποθετηρίου](docs/REPOSITORY_GUIDE.md) · [ROS 2 Jazzy](ros2_ws/) · [Πρωτόκολλα αναπαραγωγής](docs/REPRODUCIBILITY.md).

## 6. Δομή αποθετηρίου

| Φάκελος | Περιεχόμενο |
|---|---|
| [dynnav](dynnav/) | Κεντρική μηχανή πλοήγησης |
| [contributions](contributions/) | Ερευνητικές συνεισφορές |
| [robots](robots/) | Ρομποτικά μοντέλα |
| [paper](paper/) | Ερευνητικό χειρόγραφο |
| [evidence](evidence/) | Πειραματικά τεκμήρια |
| [docs](docs/) | Τεχνική τεκμηρίωση |

## Άδεια

[Apache-2.0](LICENSE).

## Επιστημονική αναφορά

Για επιστημονική αναφορά συμβουλευτείτε το [DynNav-R manuscript](paper/dynnav_r/README.md). Αναλυτικό ιστορικό: [τεκμήρια](docs/RESEARCH_RECORD_GR.md).

---

## Navigation

- [DynNav project root](README.md)
