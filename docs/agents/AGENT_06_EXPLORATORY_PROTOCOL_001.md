# Agent 06 exploratory protocol 001

Pinned source main: `d30311f9627a68a01fcbfdcab26ecbe8fc26f185`.

Input: `evidence/dataset_program_c19_c26_c27_2026-12-14.json`, C19 retained per-building counts for raw term frequency and development-fitted TF-IDF. Existing aggregate outcomes were visible before protocol creation: this is exploratory secondary analysis, not a prospective independent confirmation. No acquisition of restricted raw R2R data or training is implied.

Primary endpoint: unweighted mean of paired building-level recall@1 differences (TF-IDF minus raw TF). Secondary: recall@5, MRR. Verify identical building identities and denominators, positive counts, valid bounds, duplicate rejection and totals. Report micro differences separately (descriptive). Use all 2^B sign flips for two-sided paired permutation p-values, conditional on sign-exchangeability; Holm adjust the three endpoints. Percentile building-pair bootstrap 20,000 repetitions, seed 20261216, 95% intervals; disclose small number of buildings and no independent new sites. Retain all buildings including negative effects. No changes to original acceptance gates, and no new efficacy claim. C27: report existing train/test support without interpreting zero observed revisits as physical failure.

Known-answer tests: zero and all-positive sign flips; Holm monotonicity; deterministic bootstrap; invalid/missing/duplicate building rows. Report actual executions and exact denominators.
