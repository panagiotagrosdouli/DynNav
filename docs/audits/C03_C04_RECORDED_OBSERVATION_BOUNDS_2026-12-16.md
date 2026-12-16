# C03–C04 observed-label bounds

C03 retains the pinned LILocBench fit and held-out sessions, fixed sampled queries, additive risk weights and path outcomes. It now reports per-query candidate-minus-shortest occupied-fraction bounds, with the same unknown cell assigned the same label for both routes. Integer coefficients preserve exact cancellation. This is a partial-identification analysis of later scan labels, not confidence intervals, causal effects, or collision probabilities. Mean query bounds are conservative across repeated windows. The shared additive search rejects malformed grids and negative/nonfinite costs before planning.

C04 verifies the already-registered source pins within the CLI as well as CI. It reports strict/optimistic loss fractions relative to each initially reachable component of the prior-free graph and distinguishes observed-blocked bases from unknown bases. Unknown cells are unavailable in the strict graph, retained in the optimistic graph unless observed blocked. This does not account for newly opened routes outside the prior graph, physical dynamics, causal closures or actual return execution. Existing output fields, frozen source choices and retained results are preserved.

New regression fixtures are synthetic; new real-data artifacts and CI require verification. No physical trials or new empirical superiority claim.
