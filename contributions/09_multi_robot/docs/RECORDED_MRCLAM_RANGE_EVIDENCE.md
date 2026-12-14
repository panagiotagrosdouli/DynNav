# C09 — recorded inter-robot ranging / Πραγματικές μετρήσεις απόστασης

Exploratory offline evaluation, 2026-12-10. Source: UTIAS MR.CLAM Dataset1, https://doi.org/10.1177/0278364911398404. Five actual robot range/bearing logs and barcode map retrieved from https://github.com/1988kramer/UTIAS-practice/tree/ed9ec8192b803c90aa0335b6c77850f17e5e8f4c/MRCLAM_Dataset1. Pinned Git blobs and file lengths are recorded in [evidence](../../../evidence/c09_mrclam_recorded_ranges_2026-12-10.json). The original archive has not been independently byte-compared; no raw data redistributed.

## Method and results

- 33,947 original measurement rows; 6,453 directed inter-robot range observations spanning all 20 directed pairs. 27,491 landmark rows and 3 unknown barcodes excluded. No artificial observations.
- Split at global recorded time midpoint (1248273018.5455 s), using each directed pair separately; compare last available observation with its fixed training median on the same 3,333 scored second-half observations.
- Pooled MAE: last observation 0.07652655 m; training median 1.26898095 m. Last observation is better on all 20 pairs in this exploratory same-session evaluation. Results are conditional on being observed, not a fixed-time-horizon prediction or new-session generalization.
- Minimum measured range 0.87 m; 44 observed ranges below 1 m and none below 0.5 m. These are exploratory range thresholds, not collision labels, clearance estimates or a safety certificate. Observation gaps and occlusion can hide close encounters.
- Replay: `node contributions/09_multi_robot/experiments/eval_mrclam_ranges.cjs /path/to/MRCLAM_Dataset1` validates exact Git blob hashes before analysis. The initial calculation executed via the connector on fetched text; independent Node replay and CI remain pending.

## Ελληνικά

Αξιολογήθηκαν 33.947 πραγματικές γραμμές μετρήσεων πέντε ρομπότ. Οι 6.453 αφορούν αποστάσεις μεταξύ ρομπότ (20 κατευθυνόμενα ζεύγη). Σε 3.333 παρατηρήσεις του δεύτερου χρονικού ημίσεος, η πρόβλεψη με την προηγούμενη μέτρηση έχει MAE 0,07653 m έναντι 1,26898 m για τη σταθερή διάμεσο του πρώτου ημίσεος. Το μικρότερο καταγεγραμμένο εύρος είναι 0,87 m, με 44 μετρήσεις κάτω του 1 m. Δεν πρόκειται για ανεξάρτητο ground truth, απόδειξη αποφυγής σύγκρουσης, ή αξιολόγηση του αλγορίθμου συντονισμού DynNav. Εκκρεμεί συσχέτιση με συγχρονισμένες θέσεις Vicon και πραγματικά μηνύματα συντονισμού. Διατηρούνται τα αποτελέσματα ανά ζεύγος, οι αποκλεισμοί και τα όρια του πειράματος. Δεν αναβαθμίζεται η ερευνητική ωριμότητα.
