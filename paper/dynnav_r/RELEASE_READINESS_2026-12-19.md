# DynNav publication release-readiness — 2026-12-19

This document records the current publication-facing release gate for the canonical history-conditioned safe-return paper. It is a readiness audit, not a submission or a claim of venue compliance.

## Current baseline

- Main commit: `1bc2594a806f0f479792b27f858406c9ca916706`
- The latest post-merge [CI run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/50472563822), [documentation run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/50472563833) and [C01–C26 experiment suite](https://github.com/panagiotagrosdouli/DynNav/actions/runs/50472563834) completed successfully.
- The [C18 numerical shield audit](https://github.com/panagiotagrosdouli/DynNav/actions/runs/50472079916) and [C18 ROS 2 gate](https://github.com/panagiotagrosdouli/DynNav/actions/runs/50472079886) also completed successfully.
- The latest exact-head live mission evidence records C01, C03, C04 and C07 completion after an isolated C03 startup/readiness rerun. The rerun is retained as transient-startup evidence and does not establish deterministic repeatability or comparative planner efficacy.

## Gate status

| Gate | Status | Evidence or required action |
|---|---|---|
| Numerical evidence and claim scope | PASS | `paper/dynnav_r/evidence_manifest.json` and `CLAIM_EVIDENCE_MATRIX.md` remain authoritative. |
| Main CI and documentation integrity | PASS | Latest post-merge runs above are green. |
| Selected ROS 2/Nav2 mission evidence | PASS, bounded | C01/C03/C04/C07 are scoped simulation evidence; physical efficacy and general safety remain unsupported. |
| Bibliographic identity audit | PARTIAL | `BIBLIOGRAPHY_AUDIT_2026-12-16.md` records publisher/index identity checks. Complete the human full-text claim audit before submission. |
| Fresh paper build on this release candidate | OPEN | Run `paper-build.yml` at the final candidate SHA, retain the PDF, logs, source SHA and artifact digest. |
| PDF visual/page inspection | OPEN | Inspect the final rendered PDF for page count, figures, tables, references and venue formatting. |
| Security/dependency gate | OPEN | Resolve or explicitly disposition ancillary web-app dependency/security findings; do not weaken the audit. |
| Venue and policy compliance | OPEN | Candidate screen below; the author must select the venue and complete the current submission-policy review. |
| Immutable release archive | OPEN | Tag the tested commit and archive the final PDF, evidence manifest, experiment configurations, retained artifacts and provenance receipts. |

## Venue policy screen

This is a candidate comparison, not a submission decision.

- **IROS 2027:** the official IEEE RAS calendar lists a paper submission deadline of **1 March 2027** and the conference in Florence for 27 September–1 October 2027 ([official event page](https://www.ieee-ras.org/event/2027-ieee-rsj-international-conference-on-intelligent-robots-and-systems-iros-70525/)). The final conference submission instructions, page limit, anonymization, video/data rules and AI-assistance policy must be checked on the conference site when published.
- **IEEE RA-L:** submissions are open throughout the year. The official author instructions specify six pages in two-column IEEE format, with up to two additional pages at a charge, for a maximum of eight pages; supplementary text cannot be used to bypass the limit, and the review is double-anonymous ([RA-L author instructions](https://www.ieee-ras.org/publications/ra-l/ra-l-information-for-authors/), [submission procedures](https://www.ieee-ras.org/publications/ra-l/submission-procedures/)).
- **Decision:** do not submit simultaneously to IROS and RA-L. Select one active route, then prepare the manuscript format, anonymity, multimedia/data package and disclosure text for that route.

The current paper build is an eight-page IEEE manuscript. It may fit the RA-L maximum only with the applicable overlength charge and still requires the RA-L initial-submission format/anonymization review; it is not automatically IROS-compliant.

## Publication claim boundary

The supported claim is mechanism-focused: executed action history can carry recoverability-relevant information when actions activate stochastic future topology hazards. The current evidence does not establish physical-robot efficacy, calibrated real-world recovery probabilities, arbitrary-map generalization, universal planner superiority or a stable comparative Gazebo efficacy effect.

The V4 belief-conditioned track and the broader C01–C27 dataset programme remain separate follow-up work. Their partial or exploratory results must not be silently incorporated into the canonical publication claim.

## Definition of done

The release gate is closed only after the final SHA has:

1. passed the required repository, documentation and paper checks;
2. passed the final bibliography/provenance review;
3. received final PDF/page/figure inspection;
4. been reviewed against the selected venue policies; and
5. been tagged with all publication artifacts retained immutably.
