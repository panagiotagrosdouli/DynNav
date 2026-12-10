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

## Offline evaluator contract (2026-12-10, before dataset access)

Implementation: [eval_navbot25_recorded.py](../experiments/eval_navbot25_recorded.py). The five allowlisted features follow Table 3 of the source article (https://pmc.ncbi.nlm.nih.gov/articles/PMC13080677/): Flow Duration, Tot Fwd Pkts, Tot Bwd Pkts, Fwd Pkt Len Mean, Bwd Pkt Len Mean. The baseline uses absolute median deviation divided by development MAD for duration; the multivariate score is the maximum of the standardized absolute deviations. Zero-MAD features are excluded; zero-MAD duration or fewer than two active features blocks evaluation. Empirical 95th percentile of benign calibration scores is fixed before scoring the holdout; ties are classified normal. Minimum calibration size is 20 valid flows. This is descriptive calibration, not a row-IID false-positive guarantee.

The JSON manifest requires dataset_doi, version, license, source_url, boundary_evidence, partition_unit (original_complete_capture), explicit Boolean label_map (true = anomalous scenario), and captures with capture_id, relative path, sha256, split (development/calibration/evaluation), boundary_reference and whole_capture=true. Only independently documented complete captures are supported. Manifest declarations do not establish true independence by themselves; verify original capture boundaries and source permissions manually. No random row splits, merged CSV partitions, or assumed seven-minute repetition reconstruction.

Run locally after acquisition and provenance review:
`python contributions/08_security_ids/experiments/eval_navbot25_recorded.py --manifest /path/to/manifest.json --data-dir /path/to/captures --output /path/to/new_report.json`

Local Python 3.13.5 executed nine native unittest contract checks successfully on byte-identical Git source files. These use small artificial fixtures exclusively to test software, never to estimate detector performance. No dataset observations were acquired or scored. GitHub CI remains unavailable. Source article describes scenario-level labels and provides inconsistent timeout descriptions in different sections; actual extraction settings must be verified before an event-level analysis.

Ελληνικά: Ο αξιολογητής είναι έτοιμος για ελεγμένες, πλήρεις καταγραφές. Πέρασαν εννέα τοπικές δοκιμές λογισμικού, όχι πείραμα ανίχνευσης. Δεν υπάρχουν νέα πραγματικά αποτελέσματα C08. Η βαθμονόμηση στο εμπειρικό 95ο εκατοστημόριο δεν αποτελεί εγγύηση ψευδών συναγερμών σε ανεξάρτητο περιβάλλον.

Final local test source Git blobs: evaluator `d2bbf05742e6c756f1cf7d41a45427a0d3d93905`, tests `e75831427e72a7c566f4bc41854ddb39b78794af`. Added tests reject duplicate bytes under different capture IDs and reject a mixed-label capture as the sole benign holdout. Native unittest: 9 passed, 0 failed. No actual NAVBOT25 data were downloaded.
