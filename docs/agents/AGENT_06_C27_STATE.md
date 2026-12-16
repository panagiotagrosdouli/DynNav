# Agent 06 — C27 gap integrity work package
Date: 2026-12-16. Starting main: d30311f9627a68a01fcbfdcab26ecbe8fc26f185.
Branch: ultimate/agent-06-c27-gap-integrity. Parent Agent 06 state: PR #519, head b6b46fa8aa78bbeba70d19369b3a142685c5ca69. Separate branch avoids changing reviewed PR #519. Agent 12 owns integration. Search of open C27 PRs #514/#517/#527/#213 found no changed c27_session_revisit.py paths; this is Agent 06 dataset preprocessing, no shared workflow edits.

## Reproduced defect and correction
Fetched pinned scripts/dataset_program/c27_session_revisit.py; local git hash-object verified original blob eb8401d15ea56fb80f0faf34c977f4c697a01987. The script checked only the raw intervals bracketing integer-second resampling points, missing over-limit gaps between such points. Synthetic dense fixture: t=np.arange(0,90.01,.05), x=.1*t, y=theta=0. Original accepted windows [11,51] with no gap, and incorrectly accepted [11,51] after removing t strictly between (15.1,15.9), (5.1,5.9), or (45.1,45.9), measured max gaps 0.85, 0.85, 0.80 seconds (floating precision). This is a unit-level counterexample, not a recorded or physical result.

Fix: count all over-limit raw timestamp intervals via prefix sums over the entire bracketed case window. Preserve original integer-sample feature and label construction, frozen PAST=10, FUTURE=30, STRIDE=40, RADIUS=.30, MAX_GAP=.25 and minimum class support. Add per-source candidate/exclusion/retention counts and protocol_revision raw_gap_integrity_v2; clarify label is a 1 Hz interpolation proxy. No alteration of previously retained evidence; future runs must retain their distinct protocol revision. No claim that previous real source windows were affected before inspecting them.

## Actual execution
Python 3.13.5, NumPy 2.3.5, scikit-learn 1.8.0. Executed locally using isolated reconstructed repository layout:
`python -m unittest discover -s tests/agent06 -p 'test_c27_gap_integrity.py' -v`
Exit 0. 9 tests passed in 0.003 s. Test names: test_dense_control, test_exclusion_accounting, test_frozen_parameters, test_future_gap_between_integer_samples, test_gap_in_second_window_only, test_gap_spanning_integer_sample, test_past_gap_between_integer_samples, test_short_gap_below_limit, test_stationary_already_home. Actual stdout/stderr log SHA-256 d7682cfc0641c4a01c9805a71a642051b9bfd4e720b683e7fc55db99c44ab5f4.
- Fixed script blob 6f29daf5a69403ef5a71058551e24621ff3d121e; SHA-256 88d644d5f256a557557f60eee60bed832fa8b6d4aca92b436f3c3d99e7efaa27; commit ae98eb28645eb983cda10245e28c67791dd6e6b3.
- Test blob 51a783ee7177bd68fe4f967cc8379ddf1389effe; SHA-256 c7264e8f4cc47df6fa997f0e504373a7ca2e53dca6ab72ebed688da4489bfa35; commit 6161d7649da9c28d99d3e928baa7cb54e29efe19.
Both committed blobs verified against tested local files before write.

## Scope / blockers / next
Only synthetic unit fixtures and regression validation. No new MR.CLAM bytes, source-level model execution, new scientific result, simulator or physical trials. Previously recorded DNS and licensing verification blockers remain unresolved. C27 scientific acceptance gates unchanged. Next obtain legitimately accessible source recordings and rerun revised protocol, retain exclusions and insufficient-class-support failures; check Agent 12 integration and CI. Original PR #519 code review completed with no findings, CI queued when inspected; no self-merge. Hourly Agent 06 scheduled resumption configured, no uninterrupted execution claim. No new paid infrastructure, no unauthorized deployment.
