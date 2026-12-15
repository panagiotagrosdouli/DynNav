# Folder-by-folder structural review — 2026-12-15

Inspected tree: `019522f5fa8707f6c0bb4b8adc210084df11387d`. This inventory includes all tracked paths, not a claim that each file was read or executed. No raw or retained experimental evidence was changed.

| Folder | Tracked files |
|---|---:|
| _misc | 3 |
| .github | 129 |
| .streamlit | 1 |
| .v4 | 2 |
| (root files) | 51 |
| analysis | 40 |
| app | 28 |
| apps | 14 |
| assets | 30 |
| benchmarks | 45 |
| code_scripts | 1 |
| configs | 25 |
| contributions | 1854 |
| core | 26 |
| cpp_extension | 4 |
| cybersecurity_ros2 | 11 |
| data | 3 |
| data_curriculum | 3 |
| datasets | 9 |
| debug | 1 |
| docs | 138 |
| dynnav | 153 |
| evidence | 94 |
| experiments | 34 |
| figures | 5 |
| generators | 14 |
| ig_explorer | 8 |
| launch | 2 |
| logs_ablation | 2 |
| logs_benchmark | 4 |
| logs_calibration | 7 |
| logs_calibration_ensemble | 6 |
| logs_ood | 4 |
| logs_real_world | 6 |
| modules | 71 |
| nav_research | 18 |
| neural_uncertainty | 74 |
| paper | 27 |
| pdfs | 26 |
| photogrammetry_module | 6 |
| research_experiments | 83 |
| research_results | 1 |
| resource | 2 |
| results | 193 |
| robots | 36 |
| ros2 | 1 |
| ros2_ws | 253 |
| scripts | 210 |
| src | 57 |
| test | 3 |
| tests | 187 |
| tools | 7 |
| utils | 29 |
| vercel_app | 11 |
| website | 26 |

## Findings and scope

- All three web package manifests match their lockfile root dependency declarations at the preceding merged snapshot. Build and audit still require CI.
- The 23 ROS package manifests in that snapshot include two distinct legacy `nav_research` declarations. Canonical and historical workspaces must be built separately.
- The Streamlit documentation page referenced ten absent Markdown files; replaced the curated catalogue with existing tracked documents.
- Streamlit reports require `tabulate`; added dashboard dependency, validated synthetic experiment manifest fields, and exported unreachable route costs as JSON null rather than non-standard Infinity. Historical evidence is untouched.
- The dependency-light occupancy grid and risk-aware planner now reject non-finite occupancy and invalid planner weights.
- New full-tree static audit reports parse failures and duplicate ROS names, without executing arbitrary code or changing historical results. Canonical syntax and npm lockfile errors fail CI; legacy diagnostics remain visible.

Full runtime validation, physical robot trials, independent scientific replication and line-by-line review of all files remain separate gates.
