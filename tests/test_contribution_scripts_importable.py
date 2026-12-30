"""Contribution scripts must be able to find every module that lives in this repository."""

import ast
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = sorted(
    path
    for path in (ROOT / "contributions").rglob("*.py")
    if "_REPO_ROOT / _folder" in path.read_text(encoding="utf-8")
)


def test_scripts_with_declared_folders_exist():
    assert SCRIPTS


@pytest.mark.parametrize("path", SCRIPTS, ids=lambda path: str(path.relative_to(ROOT / "contributions")))
def test_declared_folders_provide_the_imports(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    loop = next(node for node in tree.body if isinstance(node, ast.For) and getattr(node.target, "id", "") == "_folder")
    folders = [path.parent, *(ROOT / name for name in ast.literal_eval(loop.iter))]
    assert all(folder.is_dir() for folder in folders)
    local = {file.stem for file in (*ROOT.glob("core/*.py"), *ROOT.glob("utils/*.py"), *ROOT.glob("generators/*.py"),
                                    *ROOT.glob("contributions/*/code/*.py"))}
    wanted = {node.module.split(".")[0] for node in ast.walk(tree)
              if isinstance(node, ast.ImportFrom) and node.module and node.level == 0}
    wanted |= {name.name.split(".")[0] for node in ast.walk(tree) if isinstance(node, ast.Import) for name in node.names}
    missing = {name for name in wanted & local - set(sys.stdlib_module_names)
               if not any((folder / f"{name}.py").is_file() for folder in folders)}
    assert not missing


def test_demo_runner_stages_retained_inputs(tmp_path):
    script = "contributions/04_irreversibility_returnability/experiments/run_irreversibility_demo.py"
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts/run_contribution_demo.py"), script, "--out-dir", str(tmp_path)],
        cwd=ROOT, capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 0, result.stderr
    assert (tmp_path / "coverage_grid_with_uncertainty.csv").is_file()


def test_demo_runner_keeps_results_written_beside_the_script(tmp_path):
    folder = "contributions/01_learned_astar"
    probe = ROOT / folder / "experiments" / "_probe_runner_isolation.py"
    tracked = ROOT / folder / "README.md"
    original = tracked.read_bytes()
    probe.write_text(
        "from pathlib import Path\n"
        "base = Path(__file__).resolve().parents[1]\n"
        "(base / 'README.md').write_text('overwritten')\n"
        "(base / '_probe_new.csv').write_text('new')\n",
        encoding="utf-8",
    )
    try:
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts/run_contribution_demo.py"), str(probe), "--out-dir", str(tmp_path)],
            cwd=ROOT, capture_output=True, text=True, timeout=120,
        )
        assert result.returncode == 0, result.stderr
        assert tracked.read_bytes() == original
        assert not (ROOT / folder / "_probe_new.csv").exists()
        assert (tmp_path / "contribution/README.md").read_text() == "overwritten"
        assert (tmp_path / "contribution/_probe_new.csv").read_text() == "new"
    finally:
        tracked.write_bytes(original)
        probe.unlink()
