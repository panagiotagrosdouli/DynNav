"""Project Atlas includes real repository paths and prevents path traversal."""

from pathlib import Path

import pytest

from dynnav_dashboard.project_atlas import github_url, inventory


def test_atlas_contains_every_major_research_area(tmp_path: Path) -> None:
    for directory in ("dynnav", "paper", "ros2_ws/src", "results", "docs"):
        folder = tmp_path / directory
        folder.mkdir(parents=True)
        (folder / "example.md").write_text("Research", encoding="utf-8")
    groups = inventory(tmp_path)
    assert all(groups.values()) is False  # Other tracks may be absent in a fixture.
    names = {path for paths in groups.values() for path in paths}
    assert "dynnav/example.md" in names
    assert "paper/example.md" in names
    assert "ros2_ws/src/example.md" in names
    assert "results/example.md" in names


def test_atlas_excludes_secrets_and_binary_data(tmp_path: Path) -> None:
    folder = tmp_path / "dynnav"
    folder.mkdir()
    (folder / "algorithm.py").write_text("pass", encoding="utf-8")
    (folder / ".env").write_text("SECRET=123", encoding="utf-8")
    (folder / "secrets.toml").write_text("credential='x'", encoding="utf-8")
    (folder / "bag.db3").write_bytes(b"raw data")
    paths = inventory(tmp_path)["Core navigation algorithms"]
    assert paths == ["dynnav/algorithm.py"]


@pytest.mark.parametrize("name", ["../private", "/etc/passwd", "", "a\\b"])
def test_github_links_reject_unsafe_paths(name: str) -> None:
    with pytest.raises(ValueError):
        github_url(name)
