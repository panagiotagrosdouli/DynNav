# DynNav Implementation Status

## Summary (as of 2026-12-31)

| Component | Status | Notes |
|-----------|--------|-------|
| Core hazard model (`dynnav/commitment_hazard.py`) | ✅ Complete | CommitmentClosure, CommitmentHazardModel, exact_history_conditioned_return_probability |
| Recoverability engine (`dynnav/recoverability_belief.py`, `recoverability_joint.py`, `recoverability_cut.py`) | ✅ Complete | TopologyHazardBelief, JointTopologyHazardBelief, exact_safe_return_probability |
| Planners (`dynnav/planners/`) | ✅ Complete | 15 planner variants including commitment_aware_astar, commitment_cut_astar, compressed_commitment_astar, robust_commitment_astar, belief_commitment_astar, scenario_commitment_astar |
| Baseline A\* (`dynnav/planners/astar.py`) | ✅ Complete | AStarResult dataclass, Manhattan heuristic |
| Grid map (`dynnav/planners/grid_map.py`) | ✅ Complete | GridCell, GridMap, 4-connectivity neighbors |
| Streamlit dashboard (`app/`) | ✅ Importable | Run `streamlit run app/dashboard.py`; CI starts the container and checks its health endpoint |
| FastAPI REST (`apps/api/`) | ✅ Present | Run `uvicorn apps.api.main:app`; CI starts it, runs an experiment from a browser and builds its container |
| Robot fleet SDF (`ros2_ws/`) | ✅ Present | 26 Gazebo platforms; run in CI with ROS 2 Jazzy, Nav2 and Gazebo |
| Test suite | ✅ Passing | `tests/` runs in CI on Python 3.10, 3.11 and 3.12; see the workflow for current counts |
| Ruff (`dynnav/`) | ✅ All checks passed | |
| Ruff (`tests/`) | ✅ All checks passed | E701/E702 suppressed for compressed test style; B023 fixed |
| Black formatting | ✅ Configured | line-length 120, target-version py310 |
| CI workflow | ✅ Valid YAML | `.github/workflows/ci.yml` — Python 3.10/3.11/3.12 matrix |
| Documentation | ✅ Present | `SYSTEM_ARCHITECTURE.md`, `KNOWN_LIMITATIONS.md`, `REPRODUCIBILITY.md`, `ROADMAP.md` |

## Planner Inventory

| File | Planner | Description |
|------|---------|-------------|
| `astar.py` | `astar` | Baseline A\* with unit cost |
| `self_aware_astar.py` | `self_aware_astar` | Recoverability-weighted A\* |
| `commitment_aware_astar.py` | `commitment_aware_astar` | History-conditioned augmented-state A\* |
| `commitment_cut_astar.py` | `commitment_cut_astar` | Cut-set topology hazard planner |
| `compressed_commitment_astar.py` | `compressed_commitment_astar` | Memory-efficient commitment planner |
| `robust_commitment_astar.py` | `robust_commitment_astar` | Worst-case robust commitment planner |
| `belief_commitment_astar.py` | `belief_commitment_astar` | Belief-state commitment planner |
| `scenario_commitment_astar.py` | `scenario_commitment_astar` | Scenario-enumeration commitment planner |
| `recoverability_astar.py` | `recoverability_astar` | Direct recoverability-aware A\* |
| `recoverability_dstar_lite.py` | `recoverability_dstar_lite` | D\*-Lite variant with recoverability |
| `hazard_reliability_astar.py` | `hazard_reliability_astar` | Reliability-based hazard planning |
| `online_recoverability.py` | `online_recoverability` | Online recoverability monitor |
| `commitment_safe_return_astar.py` | `commitment_safe_return_astar` | Safe-return commitment planner |
| `dynamic_self_aware_astar.py` | `dynamic_self_aware_astar` | Dynamic replanning variant |
| `exact_belief_policy.py` | `exact_belief_policy` | Exact belief-state policy solver |

## Known Gaps

- **ROS 2 / Nav2 integration**: Tested in CI with Gazebo; no physical robot trials. See `KNOWN_LIMITATIONS.md`.
- **GPU acceleration**: Not implemented; all computation is CPU-bound numpy/scipy.
- **Hardware validation**: 26 robot platforms defined in SDF; real-world runs require external data contracts (see `.github/workflows/`).
- **Dashboard**: every page is run by `tests/test_dashboard_pages.py`; it is not tested in a real browser.
