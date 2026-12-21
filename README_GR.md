# DynNav
### Αυτόνομη πλοήγηση βάσει ιστορικού υπό στοχαστικές μεταβολές τοπολογίας

**Panagiota Grosdouli · Ερευνητικό λογισμικό ρομποτικής**

[English](README.md) · [Ερευνητικό χειρόγραφο](paper/dynnav_r/README.md) · [Ιστότοπος](https://dyn-nav.vercel.app) · [Αναλυτικά τεκμήρια](RESEARCH_RECORD_GR.md)

![Ερευνητικός χάρτης DynNav](assets/readme/dynnav_living_map.svg)

## Περίληψη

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
| ![Atlas](assets/contributions/C01_overview.svg) | ![Odysseus](assets/contributions/C04_overview.svg) | ![Scout](assets/contributions/C07_overview.svg) |
| [C01 · Atlas](contributions/01_learned_astar/README_GR.md) | [C04 · Odysseus](contributions/04_irreversibility_returnability/README_GR.md) | [C07 · Scout](contributions/07_next_best_view/README_GR.md) |

[26 καταχωρισμένες συνεισφορές και θεωρητική πρόταση C27](contributions/README_GR.md) · [Στόλος προσομοιωμένων ρομπότ](robots/README.md).

## 4. Πειραματική τεκμηρίωση

| Κατηγορία | Επιστημονικό όριο |
|---|---|
| Μαθηματική ανάλυση | Ισχύς υπό δηλωμένες υποθέσεις |
| Συνθετικά πειράματα | Ελεγχόμενες περιπτώσεις |
| Καταγραφές αισθητήρων | Αξιολόγηση εκτός σύνδεσης |
| Gazebo / ROS 2 | Προσομοιωμένη εκτέλεση συγκεκριμένων σεναρίων |
| Φυσική επικύρωση | Απαιτεί χωριστές δοκιμές υλικού |

[Πίνακας ισχυρισμών και τεκμηρίων](CLAIM_EVIDENCE_MATRIX.md) · [Αναλυτικές μετρήσεις και αρνητικά αποτελέσματα](RESEARCH_RECORD_GR.md).

## 5. Αναπαραγωγή

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev,researcher,dashboard]"
pytest -q
streamlit run app/dashboard.py
```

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
