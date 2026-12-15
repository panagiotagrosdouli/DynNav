#!/usr/bin/env python3
from __future__ import annotations

import importlib
import json
from pathlib import Path

from dynnav_dashboard.contributions import RENDERERS
from dynnav_dashboard.registry import load_contribution_registry
from dynnav_dashboard.real_data_evidence import load_lilocbench_evidence
from dynnav_dashboard.recorded_programme import load_recorded_programme
from dynnav_dashboard.recorded_sensor_evidence import parse_report
from dynnav_dashboard.recorded_sensor_timing import parse_timing_report
from dynnav_dashboard.recorded_header_tf_evidence import parse_header_tf
from dynnav_dashboard.recorded_odom_bridge_evidence import parse_bridge_report
from dynnav_dashboard.odom_projection_evidence import parse_projection_report
from dynnav_dashboard.real_trajectory_alignment import parse_candidate_alignment


REQUIRED_PAGES = {
    "app/dashboard.py",
    "app/pages/01_Home.py",
    "app/pages/02_Robot_Lab.py",
    "app/pages/03_Scenario_Builder.py",
    "app/pages/04_Planner_Arena.py",
    "app/pages/05_Belief_Mapping_Lab.py",
    "app/pages/06_Risk_Safety_Lab.py",
    "app/pages/07_Dynamic_Obstacles.py",
    "app/pages/08_Multi_Robot_Lab.py",
    "app/pages/09_Contribution_Explorer.py",
    "app/pages/10_Experiment_Studio.py",
    "app/pages/11_Results_Reports.py",
    "app/pages/12_Documentation.py",
    "app/pages/13_System_Status.py",
    "app/pages/14_Publication_Evidence.py",
    "app/pages/15_Real_Robot_Data.py",
    "app/pages/16_Complete_Project.py",
    "app/pages/17_Recorded_Sensors.py",
    "app/pages/18_History_Conditioned_Lab.py",
}

REQUIRED_APP_ASSETS = {
    "app/README.md",
    ".streamlit/config.toml",
    ".github/workflows/streamlit-dashboard.yml",
    "src/dynnav_dashboard/contribution_registry.yaml",
    "Dockerfile",
    ".dockerignore",
    "tests/test_streamlit_lab_smoke.py",
    "app/data/lilocbench_real_map_validation.json",
    "src/dynnav_dashboard/project_atlas.py",
    "src/dynnav_dashboard/recorded_sensor_evidence.py",
    "app/data/recorded_dingo_sensors_summary.json",
    "app/data/recorded_dingo_timing_summary.json",
    "src/dynnav_dashboard/recorded_sensor_timing.py",
    "src/dynnav_dashboard/recorded_header_tf_evidence.py",
    "app/data/recorded_dingo_header_tf_summary.json",
    "app/data/recorded_dingo_odom_bridge_summary.json",
    "src/dynnav_dashboard/recorded_odom_bridge_evidence.py",
    "src/dynnav_dashboard/odom_projection_evidence.py",
    "app/data/recorded_dingo_odom_projection.json",
    "src/dynnav_dashboard/real_trajectory_alignment.py",
    "app/data/dingo_candidate_odom_gt_alignment.json",
}


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    failures: list[str] = []

    for path in sorted(REQUIRED_PAGES):
        if not (root / path).is_file():
            failures.append(f"missing page: {path}")

    for path in sorted(REQUIRED_APP_ASSETS):
        if not (root / path).is_file():
            failures.append(f"missing application asset: {path}")

    try:
        load_lilocbench_evidence()
    except (OSError, ValueError, KeyError, TypeError) as exc:
        failures.append(f"real-data evidence invalid: {exc}")

    try:
        sensor_file = root / "app/data/recorded_dingo_sensors_summary.json"
        parse_report(sensor_file.read_text(encoding="utf-8"))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        failures.append(f"recorded-sensor evidence invalid: {exc}")

    try:
        sensor_file = root / "app/data/recorded_dingo_sensors_summary.json"
        timing_file = root / "app/data/recorded_dingo_timing_summary.json"
        original = parse_report(sensor_file.read_text(encoding="utf-8"))
        parse_timing_report(timing_file.read_text(encoding="utf-8"), expected_bag_sha256=original["bag_sha256"])
    except (OSError, ValueError, KeyError, TypeError) as exc:
        failures.append(f"recorded-timing evidence invalid: {exc}")

    try:
        sensor_file = root / "app/data/recorded_dingo_sensors_summary.json"
        tf_file = root / "app/data/recorded_dingo_header_tf_summary.json"
        original = parse_report(sensor_file.read_text(encoding="utf-8"))
        parse_header_tf(tf_file.read_text(encoding="utf-8"), expected_sha=original["bag_sha256"])
    except (OSError, ValueError, KeyError, TypeError) as exc:
        failures.append(f"recorded-header-TF evidence invalid: {exc}")

    try:
        original = parse_report((root / 'app/data/recorded_dingo_sensors_summary.json').read_text(encoding='utf-8'))
        parse_bridge_report(
            (root / 'app/data/recorded_dingo_odom_bridge_summary.json').read_text(encoding='utf-8'),
            source_sha=original['bag_sha256'],
        )
    except (OSError, ValueError, KeyError, TypeError) as exc:
        failures.append(f'recorded odometry frame bridge evidence invalid: {exc}')

    try:
        pinned_sensor = parse_report((root / 'app/data/recorded_dingo_sensors_summary.json').read_text(encoding='utf-8'))
        parse_projection_report(
            (root / 'app/data/recorded_dingo_odom_projection.json').read_text(encoding='utf-8'),
            expected_sha=pinned_sensor['bag_sha256'],
        )
    except (OSError, ValueError, KeyError, TypeError) as exc:
        failures.append(f'odom-frame LiDAR projection evidence invalid: {exc}')

    try:
        sensor = parse_report((root / 'app/data/recorded_dingo_sensors_summary.json').read_text(encoding='utf-8'))
        parse_candidate_alignment(
            (root / 'app/data/dingo_candidate_odom_gt_alignment.json').read_text(encoding='utf-8'),
            expected_bag_sha256=sensor['bag_sha256'],
        )
    except (OSError, ValueError, KeyError, TypeError) as exc:
        failures.append(f'held-out GT alignment evidence invalid: {exc}')

    try:
        load_recorded_programme()
    except (OSError, ValueError, KeyError, TypeError) as exc:
        failures.append(f"recorded-data programme invalid: {exc}")

    registry = load_contribution_registry()
    expected_ids = [f"C{i:02d}" for i in range(1, 27)]
    if [item.id for item in registry] != expected_ids:
        failures.append("contribution registry is incomplete or out of order")
    if sorted(RENDERERS) != expected_ids:
        failures.append("renderer registry does not contain exactly C01-C26")

    for item in registry:
        try:
            importlib.import_module(f"dynnav_dashboard.contributions.{item.renderer}")
        except Exception as exc:
            failures.append(f"{item.id} renderer import failed: {exc}")

    dockerfile = (root / "Dockerfile").read_text(encoding="utf-8")
    if '"streamlit", "run", "app/dashboard.py"' not in dockerfile:
        failures.append("Dockerfile does not launch the Streamlit dashboard")
    if "_stcore/health" not in dockerfile:
        failures.append("Dockerfile does not define the Streamlit health check")

    report = {
        "pages_checked": len(REQUIRED_PAGES),
        "application_assets_checked": len(REQUIRED_APP_ASSETS),
        "contributions_checked": len(registry),
        "renderers_registered": len(RENDERERS),
        "docker_entrypoint_checked": True,
        "failures": failures,
    }
    report_path = root / "results/manifests/streamlit_validation.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    for failure in failures:
        print(f"ERROR {failure}")
    print(json.dumps(report, indent=2))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
