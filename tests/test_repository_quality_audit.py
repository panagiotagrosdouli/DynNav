"""Known-answer structural audit tests; not a runtime or security certificate."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_duplicate_javascript_module_candidates(tmp_path):
    for name in ("a.mjs", "b.cjs"):
        (tmp_path / name).write_text("export const value = 1;\n")
    report = load("audit_repository_dependencies").build_report(tmp_path, ["a.mjs", "b.cjs"])
    assert report["duplicate_source_content_candidates"][0]["paths"] == ["a.mjs", "b.cjs"]


def test_missing_paths_and_symlinks_are_not_read(tmp_path):
    (tmp_path / "source.py").symlink_to(tmp_path / "missing.py")
    report = load("audit_repository_dependencies").build_report(tmp_path, ["source.py", "absent.py"])
    assert sorted(report["missing_or_nonregular_tracked_paths"]) == ["absent.py", "source.py"]
    assert not report["python_parse_errors"]


def test_folder_audit_detects_external_and_cyclic_symlinks(tmp_path):
    pytest.importorskip("tomllib")
    root = tmp_path / "repo"
    root.mkdir()
    external = tmp_path / "outside.txt"
    external.write_text("external")
    (root / "outside").symlink_to(external)
    (root / "loop").symlink_to(root / "loop")
    report = load("audit_all_folders").inventory(root, ["outside", "loop"])
    findings = {(x["path"], x["kind"]) for x in report["findings"]}
    assert ("outside", "external symlink") in findings
    assert ("loop", "broken or cyclic symlink") in findings
