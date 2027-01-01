# Generators

Scripts that produce datasets, synthetic world configurations, LaTeX tables, and report artefacts used by the DynNav experiment pipeline.

## Contents

| File | Purpose |
|------|---------|
| `generate_planner_dataset.py` | Synthesise grid-world episodes and write a planner training/evaluation CSV |
| `generate_rich_planner_dataset.py` | Extended dataset generator with richer feature extraction |
| `build_pose_uncertainty_from_ukf.py` | Run a UKF over a trajectory log and emit per-step pose-uncertainty records |
| `build_world_context.py` | Build a world-context descriptor dict for a given grid configuration |
| `compute_delay_steps.py` | Compute worst-case delay steps from a timing CSV |
| `collect_ids_summary.py` | Collate per-episode intrusion-detection scores into a summary CSV |
| `log_ids_replay_csv.py` | Replay an IDS log CSV and emit per-step detection events |
| `export_tables_to_latex.py` | Convert t-test and ablation result CSVs to LaTeX `tabular` blocks |
| `generate_claims_evidence.py` | Emit a claims-to-evidence mapping from the CLAIM_EVIDENCE_MATRIX |
| `generate_dummy_ablation_runs.py` | Produce synthetic ablation-run CSVs for pipeline testing |
| `generate_dummy_video.py` | Produce a placeholder MP4 for CI pipeline testing |
| `generate_report_md.py` | Render a Markdown experiment report from a results CSV |
| `save_simple_planner_results.py` | Write simple-planner benchmark output to the standard results path |
| `save_trust_preference_results.py` | Write self-trust preference experiment output |

## Usage

```bash
# Generate a planner dataset
python generators/generate_planner_dataset.py

# Export LaTeX tables (expects t_test_results.csv and ablation_t_test_results.csv)
python generators/export_tables_to_latex.py
```

---

## Navigation

- [DynNav project root](../README.md)
