# CI resource policy

The 2026-11-29 Actions incident produced failed jobs without runner assignment or executed steps. The available API does not establish the cause; account quota, permissions and platform availability must be checked separately. This change reduces duplicate runner allocation rather than claiming to repair account-level limits.

- Normal pull requests affecting contributions, the core or the registry run the existing C01–C26 suite on a single runner with real CPU PyTorch installed, strict no-skip semantics and fresh artifacts. All 26 registered experiments remain in scope. The runner regression tests also execute.
- The 26-job independent matrix and exhaustive C02–C26 audit remain available by manual dispatch; they no longer duplicate the standard automatic suite.
- Full main audit fan-out (14 dispatched workflows) is manual-only rather than triggering on every workflow-file merge.
- Python 3.10–3.12, ROS 2, both web builds and documentation CI remain automatic. Superseded PR attempts are cancelled; manual and main runs are not cancelled by newer runs. npm and pip download caches reduce repeated downloads.
- Dataset, model training, physical and other dedicated scientific workflows are unchanged.
- Manual independent and exhaustive audits must be explicitly run when needed for release or research claims. No passing result is inferred from a skipped trigger.

No account billing settings are changed, no paid compute is authorized, and no CI success is claimed until a runner executes the jobs.
