<h1 align="center">Agora · C10</h1>
<p align="center"><strong>Ανθρωποκεντρική πλοήγηση και κοινωνικοί περιορισμοί</strong></p>
<p align="center">DynNav · Panagiota Grosdouli</p>
<p align="center"><a href="README.md">English</a> · <a href="robot/README.md">Agora</a> · <a href="RESEARCH_DOSSIER_GR.md">Αναλυτικά τεκμήρια</a></p>

<p align="center"><img src="robot/research_video.gif" width="720" alt="Agora simulation recording"></p>

*Καταγραφή προσομοίωσης, όχι φυσική επικύρωση.* [Provenance](robot/research_video.json)

## Ερευνητικό ερώτημα

Πώς ενσωματώνονται οι ανθρώπινες προτιμήσεις και το κοινωνικό πλαίσιο στον σχεδιασμό κίνησης;

## Μεθοδολογία

Η αντίληψη ανθρώπων, η γλωσσική ερμηνεία, η συμμόρφωση με κανόνες και η αξιολόγηση ανθρώπινης άνεσης αποτελούν χωριστά προβλήματα. Ενδεικτικές μετρικές είναι η ελάχιστη απόσταση από πεζούς, η διάρκεια παραβίασης ζώνης και η ολοκλήρωση αποστολής. Δεν αποτελούν πλήρη μέτρηση ηθικής αποδοχής.

| Τεκμήριο | Αποτέλεσμα |
|---|---|
| EWAP / NavWareSet | Offline αξιολόγηση ανθρώπινων τροχιών και εγγύτητας |
| Gazebo | Σταθερή προτίμηση ασφαλέστερης κίνησης και LiDAR |
| Τελικό σφάλμα | 0,04038 m |
| Ζωντανή γλωσσική ερμηνεία | Δεν έχει επικυρωθεί |

Απαιτείται ανεξάρτητη αξιολόγηση με συναίνεση συμμετεχόντων. Η γεωμετρική εγγύτητα δεν ισοδυναμεί με κοινωνική αποδοχή.

[EWAP](../../evidence/c10_ewap_pedestrian_context_2026-12-10.json) · [NavWareSet](../../evidence/c10_navwareset_proximity_2026-12-10.json) · [Mission report](../../docs/PHASE2_RESULTS.md)

## Ρομποτική πλατφόρμα

| Σχεδιαστικό διάγραμμα | Μετρημένη κίνηση |
|:---:|:---:|
| ![Agora](robot/overview.svg) | ![Trajectory](robot/measured_commissioning.svg) |

## Αναπαραγωγή

[Πλήρης τεκμηρίωση](RESEARCH_DOSSIER_GR.md) · [Experiments](experiments/) · [Tests](tests/) · [Fleet guide](../../robots/README.md).
