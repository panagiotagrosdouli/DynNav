<h1 align="center">Convoy · C09</h1>
<p align="center"><strong>Συντονισμός πολλαπλών ρομπότ υπό αβεβαιότητα</strong></p>
<p align="center">DynNav · Panagiota Grosdouli</p>
<p align="center"><a href="README.md">English</a> · <a href="robot/README.md">Convoy</a> · <a href="RESEARCH_DOSSIER_GR.md">Αναλυτικά τεκμήρια</a></p>

<p align="center"><img src="robot/research_video.gif" width="720" alt="Convoy recorded simulation"></p>

*Καταγραφή προσομοίωσης, όχι φυσική επικύρωση.* [Provenance](robot/research_video.json)

## Ερευνητικό ερώτημα

Πώς συντονίζονται ανεξάρτητοι κινητοί πράκτορες υπό αβεβαιότητα παρατηρήσεων;

## Πλαίσιο αξιολόγησης

Για θέσεις $p_i(t)$, η ελάχιστη διαχωριστική απόσταση κέντρων ορίζεται ως

$$d_{\min}=\min_{t,i<j}\|p_i(t)-p_j(t)\|_2.$$

Απαιτούνται επίσης γεωμετρία αμαξώματος, συγχρονισμός, ποσοστό ολοκλήρωσης, αδιέξοδα και παραδοχές επικοινωνίας. Πρόκειται για προτεινόμενες μετρικές, όχι νέα πειραματικά αποτελέσματα.

| Τεκμήριο | Ερμηνεία |
|---|---|
| MR.CLAM | Πέντε ρομπότ, δέκα ζεύγη, offline αξιολόγηση |
| Gazebo με εικονικό συνεργάτη | 6 σημεία, σφάλμα 0,0585 m |
| Ανεξάρτητα αλληλεπιδρώντα ρομπότ | Δεν έχει επικυρωθεί ο συντονισμός |

[Καταγραφές αποστάσεων](../../evidence/c09_mrclam_recorded_ranges_2026-12-10.json) · [Πρόβλεψη εγγύτητας](../../evidence/c09_mrclam_proximity_forecast_2026-12-10.json) · [Αποστολή](../../robots/nine_run_49313398996.json)

## Ρομποτική πλατφόρμα

| Σχεδιαστικό διάγραμμα | Μετρημένη κίνηση προσομοίωσης |
|:---:|:---:|
| ![Convoy](robot/overview.svg) | ![Trajectory](robot/measured_commissioning.svg) |

## Αναπαραγωγή και περιορισμοί

Δεν τεκμηριώνεται φυσική επικύρωση DynNav. [Πλήρης τεκμηρίωση](RESEARCH_DOSSIER_GR.md) · [Code](code/) · [Experiments](experiments/) · [Tests](tests/) · [Fleet guide](../../robots/README.md).
