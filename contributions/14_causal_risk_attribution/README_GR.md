<h1 align="center">Socrates · C14</h1>
<p align="center"><strong>Αιτιώδης απόδοση κινδύνου</strong></p>
<p align="center">DynNav · Panagiota Grosdouli</p>
<p align="center"><a href="README.md">English</a> · <a href="robot/README.md">Socrates</a> · <a href="RESEARCH_DOSSIER_GR.md">Αναλυτικά τεκμήρια</a></p>

<p align="center"><img src="robot/research_video.gif" width="720" alt="Socrates simulation recording"></p>

*Καταγραφή προσομοίωσης, όχι φυσική επικύρωση.* [Provenance](robot/research_video.json)

<!-- replicated-study:start -->
**Επαναληπτική δοκιμή σε προσομοίωση: υποστηρίζεται.** Η ανωμαλία μηχανισμού ονομάζει συχνότερα την αιτία που εισήχθη όταν το αιτιακό μοντέλο είναι γνωστό.

Ακρίβεια πρώτης αιτίας (καλύτερο το μεγαλύτερο): 0,939 έναντι 0,492 για τη μέθοδο αναφοράς (μεγαλύτερη απόκλιση)· διαφορά 0,447 [0,44 έως 0,454], ΔΕ 95%, 200 ζευγαρωτές δοκιμές. [Πρωτόκολλο, όρια και όλα τα αποτελέσματα](../../research_experiments/replicated/README.md).
<!-- replicated-study:end -->

## Ερευνητικό ερώτημα

Πώς διακρίνονται οι αιτιώδεις επιδράσεις από τις παρατηρούμενες συσχετίσεις κινδύνου;

## Μέθοδος

Σε δομικό αιτιακό μοντέλο, η αντιπαραθετική διαφορά μπορεί να εκφραστεί ως $Y_x(u)-Y_{x'}(u)$ με κοινή εξωγενή κατάσταση $u$. Η διατύπωση δεν εξασφαλίζει ταυτοποίηση φυσικής αιτίας.

| Τεκμήριο | Αποτέλεσμα |
|---|---|
| Συνθετική γνωστή ρίζα | 40% top-1 ακρίβεια (αρνητικό αποτέλεσμα) |
| Dingo | Πραγματική οδομετρία, υποθετικές παρεμβάσεις SCM |
| Gazebo | 107 μη μηδενικές γραμμικές εντολές τροποποιήθηκαν |
| Φυσική αιτιώδης ταυτοποίηση | Δεν έχει τεκμηριωθεί |

[Διορθωμένος έλεγχος SCM](REAL_DINGO_PAIRED_SCM_AUDIT.md). Απαιτούνται ανεξάρτητες αιτιακές ετικέτες, ελεγχόμενες παρεμβάσεις και ρητές υποθέσεις ταυτοποίησης.

[Annotation audit](../../evidence/c14_robonar_annotation_audit_2026-12-10.json) · [Feedback code](../../scripts/research_missions/feedback.py) · [Route report](../../robots/fourteen_run_49315459750.json)

## Ρομποτική πλατφόρμα

| Σχεδιαστικό διάγραμμα | Μετρημένη κίνηση |
|:---:|:---:|
| ![Socrates](robot/overview.svg) | ![Trajectory](robot/measured_commissioning.svg) |

## Αναπαραγωγή

[Πλήρης τεκμηρίωση](RESEARCH_DOSSIER_GR.md) · [Experiments](experiments/) · [Tests](tests/) · [Fleet guide](../../robots/README.md).

## Καταγεγραμμένο ερευνητικό αντικείμενο (αρχική κατάσταση)

Διάκριση αιτιωδών επιδράσεων παρεμβάσεων από συσχετίσεις.

Οι ελεγχόμενες μαθηματικές μελέτες δεν είναι παρατηρημένες φυσικές παρεμβάσεις.

Καταγεγραμμένες παρεμβάσεις και ανεξάρτητες εκβάσεις· δήλωση υποθέσεων ταυτοποίησης και έλεγχος συγχυτικών παραγόντων.

---

## Navigation

- [DynNav project root](../../README.md)
- [Parent directory guide](README.md)
