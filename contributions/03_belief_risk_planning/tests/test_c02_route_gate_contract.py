"""Run the C02 -> C03 route-gate unit tests that live beside the implementation."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))

from test_c02_route_gate import Tests as TestC02RouteGate  # noqa: E402,F401
