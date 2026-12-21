<h1 align="center">Guardian · C08</h1>
<p align="center"><strong>Ανίχνευση εισβολών και εποπτική απόκριση</strong></p>
<p align="center">DynNav · Panagiota Grosdouli</p>
<p align="center"><a href="README.md">English</a> · <a href="robot/README.md">Guardian</a> · <a href="RESEARCH_DOSSIER_GR.md">Αναλυτικά τεκμήρια</a></p>

<p align="center"><img src="robot/research_video.gif" width="720" alt="Guardian recorded simulation"></p>

*Καταγραφή προσομοίωσης, όχι φυσική επικύρωση.* [Provenance](robot/research_video.json)

## Ερευνητικό ερώτημα

Πώς ανιχνεύονται ανωμαλίες τηλεμετρίας και πώς αξιολογείται χωριστά η αμυντική απόκριση;

## Μεθοδολογία αξιολόγησης

Η ανίχνευση αξιολογείται με ανάκληση $TP/(TP+FN)$, ποσοστό ψευδών συναγερμών $FP/(FP+TN)$ και καθυστέρηση ανίχνευσης. Η απόκριση απαιτεί ανεξάρτητη μέτρηση ανάκαμψης. Οι μετρικές αποτελούν προτεινόμενο πρωτόκολλο και όχι νέα αποτελέσματα.

| Τεκμήριο | Ερμηνεία |
|---|---|
| NAVBOT25 | Επισημασμένες ροές, offline αξιολόγηση |
| Dingo | Καταγραφές και χωριστά δηλωμένα τεχνητά σφάλματα |
| Gazebo | 131 μη μηδενικές γραμμικές εντολές τροποποιήθηκαν |
| Ζωντανή ανάκαμψη | Δεν έχει επικυρωθεί ανεξάρτητα |

Η επιτυχία διαδρομής δεν τεκμηριώνει αποτελεσματικότητα ανίχνευσης. Απαιτούνται ανεξάρτητες συνεδρίες και εξουσιοδοτημένες δοκιμές.

[Τεκμήρια NAVBOT25](../../evidence/c08_c25_real_navbot25_2026-12-14.json) · [Αποστολή](../../robots/fourteen_run_49315459750.json)

## Ρομποτική πλατφόρμα

| Σχεδιαστικό διάγραμμα | Μετρημένη κίνηση προσομοίωσης |
|:---:|:---:|
| ![Guardian](robot/overview.svg) | ![Trajectory](robot/measured_commissioning.svg) |

## Αναπαραγωγή και περιορισμοί

Δεν τεκμηριώνεται φυσική επικύρωση DynNav. [Πλήρης τεκμηρίωση](RESEARCH_DOSSIER_GR.md) · [Code](code/) · [Experiments](experiments/) · [Tests](tests/) · [Fleet guide](../../robots/README.md).
