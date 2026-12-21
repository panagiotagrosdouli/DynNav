<h1 align="center">Scout · C07</h1>
<p align="center"><strong>Εξερεύνηση επόμενης βέλτιστης θέσης παρατήρησης</strong></p>
<p align="center">DynNav · Panagiota Grosdouli</p>
<p align="center"><a href="README.md">English</a> · <a href="robot/README.md">Scout</a> · <a href="RESEARCH_DOSSIER_GR.md">Αναλυτικά τεκμήρια</a></p>

<p align="center"><img src="robot/research_video.gif" width="720" alt="Scout recorded simulation"></p>

*Καταγραφή προσομοίωσης, όχι φυσική επικύρωση.* [Provenance](robot/research_video.json)

## Ερευνητικό ερώτημα

Πώς επιλέγεται η επόμενη θέση παρατήρησης ώστε να αυξάνεται η γνώση του περιβάλλοντος χωρίς να χάνεται η δυνατότητα επιστροφής;

## Μαθηματικό πλαίσιο

Εννοιολογικά, η επιλογή θέσης $q$ μπορεί να διατυπωθεί ως μεγιστοποίηση του αναμενόμενου πληροφοριακού κέρδους με ποινή κόστους μετακίνησης, υπό περιορισμό εφικτής επιστροφής. Η διατύπωση αυτή περιγράφει τον ερευνητικό στόχο, όχι ακριβή εξίσωση της υλοποίησης.

$$q^*=\arg\max_{q\in\mathcal Q_{\mathrm{return}}}\left[\mathbb E[\Delta I(q)]-\lambda C(q)\right].$$

## Πειραματικά τεκμήρια

| Διάταξη | Αποτέλεσμα |
|---|---|
| Καταγραφές LiDAR δύο χώρων | Offline αξιολόγηση νεότητας |
| Scout, αρχικός ελεγκτής | Αποτυχία, 0,2806 m |
| Scout, αναθεωρημένος ελεγκτής και IMU | 2/2 σημεία, 0,0610 m |
| Κοινό TurtleBot3 live | Μη επαληθευμένη έκβαση |

Κοινό όριο σφάλματος 0,250 m. Η ορατότητα γνωστού χάρτη είναι προσεγγιστικός δείκτης, όχι μετρημένο πληροφοριακό κέρδος.

[Καταγραφές LiDAR](../../evidence/c07_two_site_recorded_novelty_2026-12-10.json) · [Αποτυχία](robot/native_mission_observed.json) · [Επιτυχής εκτέλεση](robot/native_mission_wheel_imu.json)

## Περιορισμοί

Εκκρεμεί εξερεύνηση άγνωστου χάρτη σε κλειστό βρόχο, με μέτρηση κάλυψης, κόστους, πληροφοριακού κέρδους και επιστροφής. Δεν τεκμηριώνεται φυσική επικύρωση.

## Ρομποτική πλατφόρμα

| Σχεδιαστικό διάγραμμα | Μετρημένη τροχιά προσομοίωσης |
|:---:|:---:|
| ![Scout](robot/overview.svg) | ![Trajectory](robot/native_mission_wheel_imu.svg) |

## Αναπαραγωγή

[Πλήρης τεκμηρίωση](RESEARCH_DOSSIER_GR.md) · [Code](code/) · [Experiments](experiments/) · [Results](results/) · [Fleet guide](../../robots/README.md).
