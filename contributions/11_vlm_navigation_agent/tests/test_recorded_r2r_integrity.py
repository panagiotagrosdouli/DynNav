"""Synthetic fixtures, not real R2R evidence."""
import importlib.util
import json
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("c11_recorded_r2r_integrity", Path(__file__).resolve().parents[1] / "experiments" / "eval_recorded_r2r.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

def route(scan, ident, words, n=3):
    return dict(scan=scan, path_id=ident, distance=float(ident % 5 + 1), instructions=[words]*n, path=["node"])

def data():
    return [[route("dev",757,"excluded",4),route("dev",1,"go"),route("dev",2,"go left")],[route("test",3,"go right")]]

def evaluate(rows):
    return m.evaluate([json.dumps(group) for group in rows])

def test_valid_disjoint_replay():
    assert evaluate(data())["counts"]["evaluation_routes"] == 1

def test_invalid_path_node():
    rows=data()
    rows[1][0]["path"]=[None]
    with pytest.raises(ValueError,match="Invalid annotation"):
        evaluate(rows)

def test_degenerate_regression():
    rows=data()
    rows[0][2]["instructions"]=["go"]*3
    with pytest.raises(ValueError,match="variance"):
        evaluate(rows)

def test_bool_is_not_numeric_reference():
    for value in (1,1.0):
        with pytest.raises(AssertionError):
            m.compare(True,value)
