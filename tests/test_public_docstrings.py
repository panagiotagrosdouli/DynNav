"""Public functions of the maintained packages explain themselves."""

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def undocumented(body, prefix=""):
    for node in body:
        if isinstance(node, ast.ClassDef):
            yield from undocumented(node.body, f"{node.name}.")
        elif isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            if not node.name.startswith("_") and ast.get_docstring(node) is None:
                yield prefix + node.name


def test_every_public_function_has_a_docstring():
    missing = [
        f"{path.relative_to(ROOT)}: {name}"
        for package in ("dynnav", "src/dynnav_dashboard")
        for path in sorted((ROOT / package).rglob("*.py"))
        for name in undocumented(ast.parse(path.read_text(encoding="utf-8")).body)
    ]
    assert not missing, "\n".join(missing)
