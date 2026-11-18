"""Contract tests for observational real-data trajectory replay."""

from pathlib import Path

import pytest
from PIL import Image

from scripts.replay_real_trajectory import replay


def _write_fixture(tmp_path: Path, pose_xy: list[tuple[float, float]]) -> tuple[Path, Path]:
    # Top-row image pixels become the highest-Y map cells after ROS axis flip.
    image = tmp_path / "map.png"
    Image.new("L", (5, 5), 255).save(image)
    yaml_path = tmp_path / "map.yaml"
    yaml_path.write_text(
        "image: map.png\nresolution: 1.0\norigin: [0.0, 0.0, 0.0]\n"
        "negate: 0\noccupied_thresh: 0.65\nfree_thresh: 0.196\n",
        encoding="utf-8",
    )
    poses_path = tmp_path / "poses.txt"
    poses_path.write_text(
        "".join(
            f"{i}.0 {x} {y} 0 0 0 0 1\n"
            for i, (x, y) in enumerate(pose_xy)
        ),
        encoding="utf-8",
    )
    return yaml_path, poses_path


def test_replay_preserves_skipped_cell_intervals(tmp_path: Path) -> None:
    map_yaml, poses = _write_fixture(
        tmp_path, [(0.5, 0.5), (0.6, 0.5), (1.5, 0.5), (4.5, 0.5)]
    )
    summary, rows = replay(map_yaml, poses)
    assert summary["pose_count"] == 4
    assert summary["outside_map_samples"] == 0
    assert summary["skipped_cell_intervals"] == 1
    assert summary["adjacent_cell_transitions"] == 1
    assert rows[-1]["transition_status"] == "skipped_cells_unobserved"
    assert "DynNav planner execution" in summary["not_evidence_of"]


def test_replay_flags_outside_map(tmp_path: Path) -> None:
    map_yaml, poses = _write_fixture(tmp_path, [(0.5, 0.5), (7.0, 1.5)])
    summary, rows = replay(map_yaml, poses)
    assert summary["outside_map_samples"] == 1
    assert not summary["map_membership_checks_pass"]
    assert rows[-1]["map_status"] == "outside_map"


def test_invalid_timestamp_rejected(tmp_path: Path) -> None:
    map_yaml, poses = _write_fixture(tmp_path, [(0.5, 0.5), (1.5, 0.5)])
    poses.write_text("1 0 0 0 0 0 0 1\n1 1 0 0 0 0 0 1\n", encoding="utf-8")
    with pytest.raises(ValueError, match="timestamps must increase"):
        replay(map_yaml, poses)
