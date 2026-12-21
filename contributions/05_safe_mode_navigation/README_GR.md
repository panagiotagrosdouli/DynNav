<h1 align="center">Sentinel · C05</h1>
<p align="center"><strong>Εποπτικός έλεγχος και ασφαλής υποβάθμιση</strong></p>
<p align="center">DynNav · Panagiota Grosdouli</p>
<p align="center"><a href="README.md">English</a> · <a href="robot/README.md">Sentinel</a> · <a href="RESEARCH_DOSSIER_GR.md">Αναλυτικά τεκμήρια</a></p>

<p align="center"><img src="robot/research_video.gif" width="720" alt="Sentinel recorded simulation"></p>

*Καταγραφή προσομοίωσης, όχι φυσική επικύρωση.* [Provenance](robot/research_video.json)

## Ερευνητικό ερώτημα

Πώς περιορίζεται η κίνηση όταν οι παρατηρήσεις υποδεικνύουν υποβάθμιση της λειτουργίας;

## Εποπτική αρχιτεκτονική

```mermaid
flowchart LR
 A[LiDAR και χρονικές σημάνσεις] --> B[Εποπτικός έλεγχος]
 B --> C[Επιλογή κατάστασης]
 C --> D[Εντολή ταχύτητας]
 D --> E[Ανεξάρτητη μέτρηση κίνησης]
```

Εννοιολογική αρχιτεκτονική αξιολόγησης, όχι πιστοποιημένο σύστημα ασφάλειας.

## Πειραματικά τεκμήρια

| Δοκιμή | Αποτέλεσμα |
|---|---|
| Καταγραφές Dingo | 2.400 σαρώσεις |
| Watchdog | 1.316 σαρώσεις, 20 παραλλαγές |
| Προσέγγιση στατικού τοίχου Gazebo | 167 σαρώσεις, ελάχιστη συντηρητική απόσταση 0,3172 m |
| Τελική εντολή ταχύτητας | 0 m/s |
| Φυσική πέδηση | Δεν έχει επικυρωθεί |

Η μετρημένη τελική ταχύτητα στον προσομοιωτή ήταν κάτω από 0,04 m/s. Η εντολή STOP δεν αποδεικνύει φυσική ακινητοποίηση.

[Καταγραφές LiDAR](../../evidence/c05_recorded_lidar_verified_2026-12-10.json) · [Watchdog](RECORDED_TIME_GAP_EVIDENCE_2026-12-11.md) · [Αποστολή](robot/lidar_safety_mission.json)

## Ρομποτική πλατφόρμα

| Σχεδιαστικό διάγραμμα | Μετρημένη αποστολή |
|:---:|:---:|
| ![Sentinel](robot/overview.svg) | ![Αποστολή](robot/lidar_safety_mission.svg) |

## Περιορισμοί

Απαιτούνται ανεξάρτητες μετρήσεις καθυστέρησης και απόστασης πέδησης σε φυσικό ρομπότ. Η επιτυχία σε στατικό τοίχο δεν γενικεύεται σε δυναμικά περιβάλλοντα.

## Αναπαραγωγή

[Πλήρης τεκμηρίωση](RESEARCH_DOSSIER_GR.md) · [Code](code/) · [Experiments](experiments/) · [Results](results/) · [Fleet guide](../../robots/README.md).
