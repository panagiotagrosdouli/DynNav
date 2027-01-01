"""Validation and JSON interoperability for the synthetic experiment workspace."""

from __future__ import annotations

import json
import math
from typing import Any


def validate_manifest(payload: Any) -> dict:
    """Raise ``ValueError`` unless the report has the expected form and scope."""
    if not isinstance(payload, dict) or not isinstance(payload.get("runs"), list) or not payload["runs"]:
        raise ValueError("manifest must contain a non-empty runs array")
    for index, row in enumerate(payload["runs"], 1):
        if not isinstance(row, dict):
            raise ValueError(f"run {index}: expected an object")
        if not isinstance(row.get("planner"), str) or not row["planner"]:
            raise ValueError(f"run {index}: invalid planner")
        if type(row.get("seed")) is not int or row["seed"] < 0:
            raise ValueError(f"run {index}: invalid seed")
        if type(row.get("success")) is not bool:
            raise ValueError(f"run {index}: success must be boolean")
        for key in ("risk_weight", "runtime_ms", "avg_risk", "max_risk"):
            value = row.get(key)
            if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
                raise ValueError(f"run {index}: invalid {key}")
            if key in ("avg_risk", "max_risk") and value > 1:
                raise ValueError(f"run {index}: {key} must be in [0, 1]")
        if "cost" not in row:
            raise ValueError(f"run {index}: missing cost")
        cost = row["cost"]
        if not row["success"] and (cost is None or cost == math.inf):
            continue  # accept historical Python JSON Infinity; export as null
        if type(cost) not in (int, float) or not math.isfinite(cost) or cost < 0:
            raise ValueError(f"run {index}: invalid cost")
    return payload


def export_manifest(payload: dict, *, indent: int | None = 2, sort_keys: bool = False) -> str:
    """Return the validated manifest as JSON text."""
    validate_manifest(payload)
    result = {
        **payload,
        "runs": [
            {**row, "cost": None if row["cost"] is None or row["cost"] == math.inf else row["cost"]}
            for row in payload["runs"]
        ],
    }
    return json.dumps(result, indent=indent, sort_keys=sort_keys, allow_nan=False)
