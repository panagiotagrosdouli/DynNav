import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_mission_planner import LLMMissionPlanner  # noqa: E402


@pytest.mark.parametrize("text, wanted", [
    ("Visit the kitchen after the office.", ["office", "kitchen"]),
    ("Check the living room after visiting the bedroom, then go to the exit.", ["bedroom", "living_room", "exit"]),
    ("After the office, visit the kitchen.", ["office", "kitchen"]),
    ("Before the kitchen, visit the office.", ["office", "kitchen"]),
    ("Visit the office before the kitchen.", ["office", "kitchen"]),
    ("Go to the kitchen, and after that the office.", ["kitchen", "office"]),
    ("Go to the kitchen but do not enter the bedroom.", ["kitchen"]),
    ("Do not enter the bedroom, go to the kitchen.", ["kitchen"]),
    ("Avoid the bathroom and the bedroom and go to the office.", ["office"]),
    ("Go to the office without passing the corridor.", ["office"]),
    ("Don't go to the kitchen but visit the office.", ["office"]),
    ("Go to the kitchen, then the office and finally the exit.", ["kitchen", "office", "exit"]),
    ("Do not hurry.", []),
    ("Visit not only the kitchen but also the office.", ["kitchen", "office"]),
    ("Do not forget to visit the kitchen.", ["kitchen"]),
    ("Don't forget the kitchen and the office.", ["kitchen", "office"]),
    ("Never skip the kitchen.", ["kitchen"]),
    ("Do not avoid the kitchen.", ["kitchen"]),
    ("Do not leave without checking the bedroom.", ["bedroom"]),
    ("Go to the kitchen, not the office.", ["kitchen"]),
    ("Visit every room except the bathroom: the kitchen, the office.", ["kitchen", "office"]),
    ("Never go into the bedroom.", []),
])
def test_order_and_exclusion(text, wanted):
    mission = LLMMissionPlanner()._keyword_fallback(text)
    assert [w.label for w in mission.waypoints] == wanted
    assert [w.priority for w in mission.waypoints] == list(range(1, len(wanted) + 1))
