"""Every repository script must be able to find the repository modules it imports."""

import ast
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _scripts():
    try:
        listed = subprocess.run(
            ["git", "ls-files", "*.py"], cwd=ROOT, capture_output=True, text=True, check=True
        ).stdout.splitlines()
    except (OSError, subprocess.CalledProcessError):
        listed = [str(p.relative_to(ROOT)) for p in ROOT.rglob("*.py")]
    return [Path(name) for name in listed if (ROOT / name).is_file()]


def _imports(tree):
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield node.lineno, alias.name.split(".")[0]
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            yield node.lineno, node.module.split(".")[0]


def _has(folder, name):
    return (folder / f"{name}.py").is_file() or (folder / name).is_dir()


def test_local_imports_can_be_found_when_a_script_is_run_directly():
    scripts = _scripts()
    modules = {path.stem for path in scripts}
    packages = {path.parent.name for path in scripts}
    problems = []
    for path in scripts:
        if path.name.startswith("test_") or path.name == "conftest.py":
            continue
        tree = ast.parse((ROOT / path).read_text(encoding="utf-8"))
        # Imports inside try/except are optional by design.
        optional = {
            inner.lineno
            for node in ast.walk(tree)
            if isinstance(node, ast.Try)
            for inner in ast.walk(node)
            if hasattr(inner, "lineno")
        }
        path_lines = [
            node.lineno
            for node in ast.walk(tree)
            if isinstance(node, ast.Attribute) and node.attr == "path" and getattr(node.value, "id", "") == "sys"
        ]
        for line, name in _imports(tree):
            if line in optional or name in sys.stdlib_module_names:
                continue
            if name not in modules or name in packages:
                continue
            if any(_has(folder, name) for folder in (ROOT / path.parent, ROOT, ROOT / "src")):
                continue
            # The search path must be extended before the import runs.
            if not any(extended < line for extended in path_lines):
                problems.append(f"{path}:{line} imports {name}")
    assert not problems, "\n".join(problems)
