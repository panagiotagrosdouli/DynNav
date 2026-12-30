"""The verb "start" must not become a waypoint; the place "start" must."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from llm_mission_planner import LLMMissionPlanner  # noqa: E402


@pytest.mark.parametrize(
    ("instruction", "expected"),
    [
        ("start at the entrance, check the storage room, then go to the exit", ["entrance", "storage_room", "exit"]),
        ("start from the kitchen then return to start", ["kitchen", "start"]),
        ("go to the start then the kitchen", ["start", "kitchen"]),
        ("go to start in the morning", ["start"]),
    ],
)
def test_start_is_a_zone_only_when_it_names_a_place(instruction, expected):
    mission = LLMMissionPlanner()._keyword_fallback(instruction)
    assert [waypoint.label for waypoint in mission.waypoints] == expected
