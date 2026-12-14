# C10 — Real pedestrian context results / Αποτελέσματα πραγματικών καταγραφών

Protocol: [frozen diagnostic](RECORDED_PEDESTRIAN_PROTOCOL.md), commit a068dfbf03d392231fad117669a314bed8357578. [Machine-readable evidence](../../../evidence/c10_ewap_pedestrian_context_2026-12-10.json). Both complete EWAP annotation files were retrieved via GitHub and their reported Git blob IDs and byte lengths matched the pinned tree. Original archive equivalence and license are unverified. No raw files are included.

| Scene | Rows | Tracks | Scored track-frames | Neighbor-scored |
|---|---:|---:|---:|---:|
| ETH | 8908 | 360 | 8188 | 8031 |
| Hotel | 6544 | 390 | 5765 | 5670 |

| Scene | Stationary position MAE (m) | Constant velocity MAE (m) | Stationary nearest distance MAE (m) | Constant velocity nearest distance MAE (m) | False negatives at 1 m, stationary / velocity |
|---|---:|---:|---:|---:|---:|
| ETH | 0.551932 | 0.122854 | 0.206248 | 0.101486 | 294 / 345 |
| Hotel | 0.413911 | 0.085639 | 0.217466 | 0.080931 | 206 / 174 |

The constant-velocity predictor reduces mean error in both scenes, but increases missed close-neighbor observations in ETH. Lower aggregate regression error is not equivalent to improved safety classification. The common-cohort selection uses future visibility and is retrospective; it is not an online deployable detector. The 1 m threshold is descriptive, not a normative safety distance. No confidence intervals based on correlated rows are claimed.

The initial calculation ran in JavaScript over the retrieved annotation files; the Python replay and new CI workflow are supplied for independent verification, not yet executed. SCAND robot recordings remain unacquired. No physical robot, language grounding, user preferences, or ethical policy efficacy is established.

## Ελληνικά
Σε 15.452 πραγματικές παρατηρήσεις πεζών, αξιολογήθηκαν 13.953 προβλέψεις θέσης και 13.701 προβλέψεις απόστασης πλησιέστερου πεζού. Η σταθερή ταχύτητα μειώνει το μέσο σφάλμα θέσης και στις δύο σκηνές. Στην ETH όμως οι ψευδώς αρνητικές παρατηρήσεις απόστασης κάτω του 1 m αυξάνονται από 294 σε 345. Αυτό το αρνητικό εύρημα διατηρείται. Η εκτέλεση αφορά αναδρομικά επισημασμένες τροχιές πεζών, όχι δοκιμή ρομπότ ή απόδειξη κοινωνικής/ηθικής ασφάλειας.
