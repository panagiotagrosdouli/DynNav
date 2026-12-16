import json
import math

import pytest

from dynnav_dashboard.experiment_manifest import export_manifest, validate_manifest


def example():
    return {"runs": [{"planner": "Classical A*", "seed": 7, "risk_weight": 2.5,
                      "success": False, "cost": math.inf, "runtime_ms": 1.0,
                      "avg_risk": 1.0, "max_risk": 1.0}]}


def test_failed_route_exports_as_valid_json():
    data = example()
    output = export_manifest(data)
    assert "Infinity" not in output
    assert json.loads(output)["runs"][0]["cost"] is None
    assert math.isinf(data["runs"][0]["cost"])
    validate_manifest(json.loads(output))


@pytest.mark.parametrize("field,value", [("success", "false"), ("seed", -1),
    ("avg_risk", math.nan), ("max_risk", 2), ("runtime_ms", -1), ("cost", -1)])
def test_bad_row_rejected(field, value):
    data = example()
    data["runs"][0][field] = value
    with pytest.raises(ValueError):
        validate_manifest(data)


def test_missing_cost_rejected():
    data = example()
    del data["runs"][0]["cost"]
    with pytest.raises(ValueError, match="missing cost"):
        validate_manifest(data)
