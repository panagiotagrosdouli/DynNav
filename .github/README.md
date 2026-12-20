# GitHub automation

This directory contains the repository's GitHub Actions, contribution settings, and
automation contracts.

## Main workflow groups

- **Core CI** — `workflows/ci.yml`: Python 3.10–3.12 regression checks, benchmark
  smoke tests, ROS 2 Jazzy/Nav2 plugin checks, and website validation.
- **Documentation** — `workflows/documentation.yml`: recursive Markdown inventory,
  link/anchor checks, asset checks, documented-command checks, and deterministic
  manifest generation.
- **Streamlit** — `workflows/streamlit-dashboard.yml`: dashboard structure,
  contribution renderers, evidence pages, runtime smoke tests, and headless startup.
- **Web** — `workflows/web-portal.yml`: catalog synchronization, dependency audits,
  type checks, portal builds, evidence-route checks, and browser entry-point checks.
- **Research contracts** — contribution, dataset, V4, theory, evidence, and ROS 2 /
  Gazebo workflows. These are scoped validation jobs and are not interchangeable
  with the canonical Python CI.
- **Manual full audit** — `workflows/full-main-audit.yml` dispatches the selected
  manual validation workflows on `main`.

## Permission-sensitive workflows

The following workflows intentionally write to GitHub:

- `freeze-v4-manifests.yml` commits generated V4 manifests only on
  `research/belief-conditioned-v4`.
- `portfolio-videos.yml` publishes verified media only on
  `research/bilingual-contribution-portfolio`.
- `publish-reviewed-videos.yml` creates a review branch and pull request from
  reviewed artifacts; it does not push directly to `main`.

All other workflows should use read-only repository permissions unless a reviewed
workflow contract requires otherwise. Generated evidence must remain traceable to
the source revision, artifact IDs, and retained hashes.

## Local navigation

Run from the repository root:

```bash
python scripts/audit_markdown_tree.py --root .
python scripts/validate_markdown_links.py --root .
python scripts/validate_documented_commands.py --root .
python scripts/validate_streamlit_app.py
```

GitHub Actions establish clean-runner validation. Passing a workflow does not by
itself establish physical-robot efficacy, hardware safety, or a publication claim.
