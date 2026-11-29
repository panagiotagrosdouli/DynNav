"""Fixture-based inventory contract tests (no robot/evidence claims)."""
from pathlib import Path

import pytest
import yaml

from scripts.build_research_inventory import build_inventory


def make_fixture(root: Path) -> None:
    (root / "configs/contributions").mkdir(parents=True)
    contributions = []
    experiments = []
    for number in range(1, 27):
        cid = f"C{number:02d}"
        directory = f"contributions/{number:02d}_fixture"
        (root / directory / "tests").mkdir(parents=True)
        (root / directory / "algorithm.py").write_text("pass\n")
        (root / directory / "tests/test_algorithm.py").write_text("def test_ok(): assert True\n")
        runner = f"{directory}/run.py"
        (root / runner).write_text("pass\n")
        contributions.append({"id": cid, "title": cid, "status": "Experimental", "directory": directory})
        experiments.append({
            "contribution_id": cid, "experiment_id": cid.lower(), "runner": runner,
            "evidence_level": "synthetic", "hypothesis": "testable claim",
            "baselines": ["baseline"], "primary_metrics": ["success"],
            "optional_dependencies": [], "limitation": "synthetic",
            "smoke_arguments": [], "output_argument": "--out", "artifact": "fixture.csv",
        })
    (root / "configs/contributions/registry.yaml").write_text(
        yaml.safe_dump({"contributions": contributions})
    )
    (root / "configs/contributions/experiments.yaml").write_text(
        yaml.safe_dump({"experiments": experiments})
    )
    (root / "configs/contributions/real_validation_matrix.yaml").write_text(
        yaml.safe_dump({"next_real_validation": [
            {"id": f"C{number:02d}", "required_data": "real labeled data", "action": "run a real-data comparison"}
            for number in range(1, 27)
        ]})
    )


def test_inventory_is_conservative(tmp_path: Path) -> None:
    make_fixture(tmp_path)
    inventory = build_inventory(tmp_path)
    assert inventory["contribution_count"] == 26
    assert all(len(value) == 64 for value in inventory["source_sha256"].values())
    assert inventory == build_inventory(tmp_path)
    assert inventory["theory_track"]["registered_executable"] is False
    assert all(not item["evidence_verified_by_this_audit"] for item in inventory["contributions"])
    assert all(item["test_files"] for item in inventory["contributions"])
    assert all(item["output_argument"] and item["artifact"] for item in inventory["contributions"])
    assert all(item["next_real_validation"] and item["required_real_data_or_environment"] for item in inventory["contributions"])


def test_duplicate_experiment_refused(tmp_path: Path) -> None:
    make_fixture(tmp_path)
    path = tmp_path / "configs/contributions/experiments.yaml"
    data = yaml.safe_load(path.read_text())
    data["experiments"][1]["contribution_id"] = "C01"
    path.write_text(yaml.safe_dump(data))
    with pytest.raises(ValueError, match="exactly one experiment"):
        build_inventory(tmp_path)


def test_missing_runner_refused(tmp_path: Path) -> None:
    make_fixture(tmp_path)
    (tmp_path / "contributions/01_fixture/run.py").unlink()
    with pytest.raises(ValueError, match="missing registered runner"):
        build_inventory(tmp_path)
