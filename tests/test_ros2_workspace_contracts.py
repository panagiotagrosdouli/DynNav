"""Mistakes that only show on a robot: files that are not installed and dependencies that are not declared."""

import re
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

WORKSPACE = Path(__file__).resolve().parents[1] / "ros2_ws/src"
PACKAGES = {ET.parse(p).getroot().findtext("name").strip(): p.parent for p in sorted(WORKSPACE.rglob("package.xml"))}
INSTALLED = {"launch", "config", "models", "worlds", "maps", "params", "rviz", "msg", "srv", "action", "behavior_trees"}


def declared(package: Path) -> set[str]:
    return {e.text.strip() for e in ET.parse(package / "package.xml").getroot() if "depend" in e.tag and e.text}


@pytest.mark.parametrize("name", PACKAGES)
def test_package_describes_itself(name):
    root = ET.parse(PACKAGES[name] / "package.xml").getroot()
    for field in ("version", "description", "maintainer", "license"):
        assert "TODO" not in (root.findtext(field) or "TODO"), field
    assert (PACKAGES[name] / "CMakeLists.txt").exists() or (PACKAGES[name] / "setup.py").exists()


@pytest.mark.parametrize("name", PACKAGES)
def test_runtime_folders_are_installed(name):
    package = PACKAGES[name]
    rules = "".join((package / f).read_text() for f in ("CMakeLists.txt", "setup.py") if (package / f).exists())
    for folder in INSTALLED:
        if any(p.is_file() for p in (package / folder).rglob("*")):
            assert folder in rules, f"{folder}/ is not installed"


@pytest.mark.parametrize("name", PACKAGES)
def test_launch_files_use_declared_packages(name):
    package, missing = PACKAGES[name], set()
    for launch in package.rglob("*.launch.py"):
        text = launch.read_text()
        used = re.findall(r"(?:get_package_share_directory|FindPackageShare)\(\s*['\"]([\w-]+)['\"]", text)
        used += re.findall(r"\bpackage=['\"]([\w-]+)['\"]", text)
        missing |= {f"{launch.name}: {p}" for p in used if p != name and p not in declared(package)}
        assert compile(text, str(launch), "exec")
    assert not missing, missing


def test_core_package_does_not_need_ros():
    for path in (WORKSPACE.parents[1] / "dynnav").rglob("*.py"):
        for line in path.read_text().splitlines():
            assert not re.match(r"(import|from)\s+(rclpy|nav2_\w+|geometry_msgs|nav_msgs)\b", line), path
