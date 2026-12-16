"""Known-answer regressions for Python source encoding in the dependency auditor."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "audit_repository_dependencies", ROOT / "scripts" / "audit_repository_dependencies.py"
)
audit = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(audit)


@pytest.mark.parametrize("source", [
    b"# coding: latin-1\n# caf\xe9\nimport helper\n",
    b"\xef\xbb\xbfimport helper\n",
    b"import helper\n",
])
def test_valid_python_source_encoding(tmp_path, source):
    compile(source, "sample.py", "exec")  # Python compiler is the independent oracle.
    (tmp_path / "sample.py").write_bytes(source)
    (tmp_path / "helper.py").write_text("value = 1\n", encoding="utf-8")
    report = audit.build_report(tmp_path, ["sample.py", "helper.py"])
    assert report["python_parse_errors"] == []
    assert report["static_local_python_import_edges"] == [
        {"source": "sample.py", "target": "helper.py", "kind": "import"}
    ]


@pytest.mark.parametrize("source", [
    b"# coding: not-a-real-encoding\nimport helper\n",
    b"# coding: utf-8\nvalue = '\xff'\nimport helper\n",
    b"import (\n",
])
def test_invalid_python_source_encoding_or_syntax(tmp_path, source):
    with pytest.raises(SyntaxError):
        compile(source, "sample.py", "exec")
    (tmp_path / "sample.py").write_bytes(source)
    (tmp_path / "helper.py").write_text("value = 1\n", encoding="utf-8")
    report = audit.build_report(tmp_path, ["sample.py", "helper.py"])
    assert [entry["file"] for entry in report["python_parse_errors"]] == ["sample.py"]
    assert report["static_local_python_import_edges"] == []
