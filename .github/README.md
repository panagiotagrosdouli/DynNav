# GitHub Automation and Repository Governance

This directory contains the GitHub Actions workflows and contribution templates used by DynNav to support software quality, research reproducibility and evidence review.

## Directory guide

| Location | Purpose |
| --- | --- |
| [workflows/](workflows/) | Continuous integration, documentation checks, research experiments, dataset replay and robotics simulation workflows. |
| [ISSUE_TEMPLATE/](ISSUE_TEMPLATE/) | Structured reporting of benchmark results and research-module upgrades. |
| [PULL_REQUEST_TEMPLATE.md](PULL_REQUEST_TEMPLATE.md) | Review checklist for proposed repository changes. |

## Running and reviewing workflows

Open the repository's [Actions tab](https://github.com/panagiotagrosdouli/DynNav/actions) and select the relevant workflow. Consult its YAML definition for triggers, inputs, dependencies and artifact settings. Not every workflow supports manual dispatch.

When reporting a result, record the commit SHA, workflow run URL, configuration, dataset provenance and relevant artifacts. Distinguish software tests, synthetic experiments, recorded-data replay, simulation and physical robot trials. A successful workflow alone does not establish a scientific claim or physical safety guarantee.

## Related documentation

- [Project overview](../README.md)
- [Contribution guidelines](../CONTRIBUTING.md)
- [Reproducibility report](../docs/research/REPRODUCIBILITY_REPORT.md)
- [Claim–evidence matrix](../CLAIM_EVIDENCE_MATRIX.md)
- [Security policy](../SECURITY.md)

## Workflow review policy

Use read-only token permissions by default and grant writes only to jobs that need them. Keep generated experiments separate from recorded-data evidence. Retain failure logs and test reports. Review workflow changes on a branch before merging; a queued or skipped run is not a pass. Pin external dependencies where practical and document any exceptions.

---

## Navigation

- [DynNav project root](../README.md)
