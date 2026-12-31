import ast
import re
import runpy
import subprocess
import sys
from pathlib import Path

import pytest

pytest.importorskip("yaml")
if sys.version_info < (3, 11):
    pytest.skip("folder audit uses Python 3.11 tomllib", allow_module_level=True)

ROOT = Path(__file__).resolve().parents[1]
inventory = runpy.run_path(str(ROOT / "scripts/audit_all_folders.py"))["inventory"]


def test_inventory_reports_parse_error_and_missing_path(tmp_path):
    (tmp_path / "a").mkdir()
    (tmp_path / "a/bad.py").write_text("if (:", encoding="utf-8")
    (tmp_path / "a/good.json").write_text('{"value": 1}', encoding="utf-8")
    report = inventory(tmp_path, ["a/bad.py", "a/good.json", "a/missing.txt"])
    assert report["folders"]["a"]["files"] == 3
    assert report["folders"]["a"]["parsed_direct_files"] == 1
    assert any(f["kind"] == "parse error" and f["path"] == "a/bad.py" for f in report["findings"])
    assert any(f["kind"] == "missing tracked file" for f in report["findings"])


def test_documentation_catalogue_paths_exist():
    page = ast.parse((ROOT / "app/pages/12_Documentation.py").read_text(encoding="utf-8"))
    assignment = next(node for node in page.body if isinstance(node, ast.Assign)
                      and any(isinstance(target, ast.Name) and target.id == "DOCUMENTS" for target in node.targets))
    for paths in ast.literal_eval(assignment.value).values():
        assert all((ROOT / path).is_file() for path in paths)


def test_tracked_paths_can_be_checked_out_on_windows():
    listed = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True)
    paths = listed.stdout.decode("utf-8").split("\0")
    bad = [path for path in paths if re.search(r'[<>:"|?*\\]|[ .](/|$)', path)]
    assert bad == []
