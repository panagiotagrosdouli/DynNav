# C08 — authentic network IDS protocol / Πρωτόκολλο πραγματικών καταγραφών

Status (2026-12-10): **protocol only; no new dataset bytes or DynNav scores obtained**. Tracks #294.

## Sources and acquisition
- NAVBOT25: Zailan, Ong, Lim, Data in Brief 65 (2026), 112617, https://doi.org/10.1016/j.dib.2026.112617; dataset https://doi.org/10.5281/zenodo.18210878. Physical TurtleBot3, ROS Noetic. The paper describes 83 flow attributes, eight conditions, twelve repetitions per condition, and scenario-level labels. The merged CSV is reported as 98.3 MB; the per-condition CSVs and timestamp metadata must be inspected to verify whether independent recordings can actually be reconstructed. Source: https://pmc.ncbi.nlm.nih.gov/articles/PMC13080677/.
- ROSPaCe: https://doi.org/10.1038/s41597-024-03311-2, ROS 2 testbed with network, OS and ROS telemetry. Separate external validation only; do not pool incompatible feature schemas.
- Zenodo record access and direct API DNS resolution failed in the current environment; no source checksum or data license verified. Do not redistribute raw files or claim acquisition.

## Frozen evaluation design (before acquisition)
1. Record dataset version, source URL, license, SHA-256 for each original input, capture boundaries, label semantics, feature units and exclusions. Do not infer recording IDs from random row partitions or treat a scenario label as event-level ground truth.
2. Use disjoint original capture/repetition groups for development, threshold calibration, and evaluation. If only one benign recording can be identified, report the independent benign holdout as unavailable; a chronological within-capture sensitivity analysis must be labeled as such. Exclude overlapping flows and any row spanning partitions. No fabricated repetitions.
3. Fit normal-reference feature scaling and anomaly scoring on development benign data only. Compare a single-feature baseline (flow duration) against a multivariate robust absolute-deviation score; freeze feature list and threshold from benign calibration data, never from test labels. Exclude IP/MAC addresses, ports, identifiers, timestamps, labels and label proxies from features; report missing/nonfinite values and zero-variance features.
4. Report each recording's valid/invalid row counts, confusion counts, false-positive fraction on benign rows, recall on labeled anomalous rows, and precision only for observed prevalence. Report macro averages by recording, not independent-row confidence intervals. Keep negative outcomes. Event detection delay only if independent synchronized event-level labels and causal feature availability are verified; otherwise unavailable.
5. The existing C08 innovation-residual monitor and trust-aware planner require synchronized sensor innovations and supervisor outcomes; this network-only baseline cannot validate either, and must not be relabeled as physical mitigation efficacy. No live attacks, traffic generation, or actuation.

## Ελληνικά
Η παρούσα έκδοση είναι προεγγραφή μεθοδολογίας, όχι εκτελεσμένο πείραμα. Το NAVBOT25 περιλαμβάνει δικτυακές καταγραφές φυσικού TurtleBot3 και το ROSPaCe διαφορετικό περιβάλλον ROS 2. Η πρόσβαση στο Zenodo απέτυχε. Δεν επαληθεύτηκαν άδεια, hashes ή πραγματικά όρια επαναλήψεων.
Η εκπαίδευση, βαθμονόμηση και αξιολόγηση θα διαχωρίζονται ανά πραγματική καταγραφή. Θα αφαιρούνται αναγνωριστικά και χρονικές στήλες από τα χαρακτηριστικά, θα παγώνουν τα κατώφλια πριν από το test και θα δημοσιεύονται όλα τα αποτελέσματα ανά καταγραφή. Χωρίς τεκμηριωμένο χρονισμό συμβάντων δεν αναφέρεται καθυστέρηση ανίχνευσης. Δεν τεκμηριώνεται φυσική ασφαλής αντίδραση ούτε ανίχνευση αλλοίωσης οδομετρίας μέσω δικτυακών χαρακτηριστικών.
