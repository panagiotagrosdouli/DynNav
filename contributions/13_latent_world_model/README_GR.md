<h1 align="center">Orion · C13</h1>
<p align="center"><strong>Λανθάνον μοντέλο κόσμου</strong></p>
<p align="center">DynNav · Panagiota Grosdouli</p>
<p align="center"><a href="README.md">English</a> · <a href="robot/README.md">Orion</a> · <a href="RESEARCH_DOSSIER_GR.md">Αναλυτικά τεκμήρια</a></p>

<p align="center"><img src="robot/research_video.gif" width="720" alt="Orion simulation recording"></p>

*Καταγραφή προσομοίωσης, όχι φυσική επικύρωση.* [Provenance](robot/research_video.json)

<!-- replicated-study:start -->
**Επαναληπτική δοκιμή σε προσομοίωση: υποστηρίζεται.** Ένα μοντέλο κίνησης προσαρμοσμένο στις καταγραφές του ρομπότ προβλέπει καλύτερα από την ιδανική κινηματική.

Σφάλμα θέσης μετά από 4 s (καλύτερο το μικρότερο): 0,023 έναντι 0,162 για τη μέθοδο αναφοράς (κινηματική πρόβλεψη)· διαφορά -0,139 [-0,148 έως -0,131], ΔΕ 95%, 300 ζευγαρωτές δοκιμές. [Πρωτόκολλο, όρια και όλα τα αποτελέσματα](../../research_experiments/replicated/README.md).
<!-- replicated-study:end -->

## Ερευνητικό ερώτημα

Πόσο αξιόπιστα προβλέπει ένα μαθημένο μοντέλο τη δυναμική του ρομπότ υπό δεδομένες ενέργειες;

## Μέθοδος

Ο πιλοτικός έλεγχος χρησιμοποιεί ντετερμινιστική μετάβαση tanh οκτώ καταστάσεων. Εννοιολογικά, $z_{t+1}=f_\theta(z_t,a_t)$. Δεν αποτελεί πλήρες στοχαστικό RSSM.

| Μέτρηση | Αποτέλεσμα |
|---|---:|
| MSE ταχύτητας persistence | 0,000579 |
| MSE μαθημένου μοντέλου | 0,000120 |
| Σχετική μείωση MSE | 79,27% |
| Τροποποιημένες μη μηδενικές εντολές | 87 |

Η μείωση υπολογίζεται από στρογγυλοποιημένες τιμές. Το κοινό σύντομο προφίλ δεν αποδεικνύει γενίκευση μεγάλου ορίζοντα. Απαιτούνται ανεξάρτητες τροχιές και σύγκριση με κινηματικά μοντέλα.

[Transition code](../../scripts/research_missions/train_transition.py) · [Measured report](../../scripts/research_missions/transition.json) · [MR.CLAM evidence](../../evidence/c13_mrclam_cross_robot_rollout_2026-12-10.json)

## Ρομποτική πλατφόρμα

| Σχεδιαστικό διάγραμμα | Μετρημένη κίνηση |
|:---:|:---:|
| ![Orion](robot/overview.svg) | ![Trajectory](robot/measured_commissioning.svg) |

## Αναπαραγωγή

[Πλήρης τεκμηρίωση](RESEARCH_DOSSIER_GR.md) · [Experiments](experiments/) · [Tests](tests/) · [Fleet guide](../../robots/README.md).

## Καταγεγραμμένο ερευνητικό αντικείμενο (αρχική κατάσταση)

Πρόβλεψη μελλοντικών καταστάσεων υπό παρατηρημένες ενέργειες.

Υπάρχει workflow δυναμικής Dingo· δεν τεκμηριώθηκε εδώ μεταφορά σε ανεξάρτητη ακολουθία ή υπεροχή λανθάνοντος μοντέλου.

Εκπαίδευση σε καταγεγραμμένα ζεύγη εντολών-κίνησης και αξιολόγηση ανεξάρτητων ακολουθιών ανά ορίζοντα πρόβλεψης.

---

## Navigation

- [DynNav project root](../../README.md)
- [Parent directory guide](README.md)
