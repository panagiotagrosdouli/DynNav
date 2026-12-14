# C11 — recorded R2R annotation context / Γλωσσικές επισημάνσεις

[Frozen protocol and declared schema exclusion](RECORDED_R2R_PROTOCOL.md); [machine-readable results](../../../evidence/c11_r2r_annotation_context_2026-12-10.json).

Development: 339 routes from 56 scans, evaluation: 783 routes from 11 disjoint scans. 3,366 human-authored instructions retained; one development path with four instead of three instructions excluded before fitting. Pinned mirror blob IDs and UTF-8 byte lengths checked. Original archive and data license not verified; no raw redistribution.

| Predictor | Held-out MAE (m) | RMSE (m) | Signed error (m) | Macro-scan MAE (m) |
|---|---:|---:|---:|---:|
| Development median | 2.134943 | 2.719446 | 0.395453 | 2.274793 |
| Word count | 2.035691 | 2.517965 | 0.623827 | 2.077583 |

Word count modestly reduces MAE/RMSE but worsens overprediction bias. The route-level reference distance is not physical robot travel. This is a deliberately weak language-only baseline; no RGB, actual VLM inference, correct goal grounding or collision/safety evidence. First calculation executed in JavaScript using retrieved JSON; Python replay is supplied but not independently executed.

The planner now explicitly asks for coordinates in the transmitted image, checks bounds in that coordinate frame and maps pixel centers to the original RGB/depth grid before projection. This fixes a coordinate mismatch but is not a calibrated camera/extrinsics model. Added contract tests for this geometry and malformed replies; native CI pending.

## Ελληνικά
Αναλύθηκαν 3.366 αυθεντικές ανθρώπινες οδηγίες σε 1.122 διαδρομές, με ανεξάρτητα κτίρια αξιολόγησης. Το μοντέλο μήκους εντολής μειώνει ελαφρά το MAE αλλά αυξάνει τη θετική μεροληψία. Δεν υπάρχει νέα αξιολόγηση VLM σε εικόνες ή φυσικό ρομπότ. Διορθώθηκε επίσης η αντιστοίχιση συντεταγμένων της αλλαγμένης εικόνας στο αρχικό RGB/depth. Η πλήρης επικύρωση εκκρεμεί.
