"""The door scene must describe the same building in Gazebo, on the map and for Nav2."""

import json
import runpy
from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")
ROOT = Path(__file__).resolve().parents[1]
SCENE = yaml.safe_load((ROOT / "scripts/doors/depot.yaml").read_text())
build = runpy.run_path(str(ROOT / "scripts/doors/build_scene.py"))
summary = runpy.run_path(str(ROOT / "scripts/doors/summarize.py"))


def test_doorways_are_open_and_walls_are_solid_on_the_map(tmp_path):
    build["draw_map"](SCENE, tmp_path)
    meta = yaml.safe_load((tmp_path / "map.yaml").read_text())
    header, size, _, pixels = (tmp_path / "map.pgm").read_bytes().split(b"\n", 3)
    width, height = map(int, size.split())
    assert header == b"P5" and len(pixels) == width * height

    def at(x, y):
        column = int((x - meta["origin"][0]) / meta["resolution"])
        row = int((y - meta["origin"][1]) / meta["resolution"])
        return pixels[(height - 1 - row) * width + column]

    for door in SCENE["doors"].values():
        x = door["from"][0]
        assert at(x, sum((door["from"][1], door["to"][1])) / 2) == 254
        assert at(x, max(door["from"][1], door["to"][1]) + 0.2) == 0
    assert at(*SCENE["safe_point"]) == at(*SCENE["goal"]) == 254


def test_planner_parameters_name_every_door_and_a_known_target():
    planner = build["planner_parameters"](SCENE, "history")
    assert planner["doors"] == list(SCENE["doors"])
    for name in planner["doors"]:
        assert planner[name]["closes"] in ("", *planner["doors"])
        assert 0.0 <= planner[name]["probability"] < 1.0


def test_each_trigger_alone_leaves_a_way_home():
    """The scene is about interaction: only both triggers together lock the robot out."""
    targets = {name: door["closes"] for name, door in SCENE["doors"].items() if door["closes"]}
    assert targets == {"north": "south", "aisle": "north"}


def test_summary_counts_failures():
    rows = [
        {"mode": "a", "out": {"outcome": "reached", "sim_seconds": 1}, "shut": ["x", "y"], "returned": False},
        {"mode": "a", "setup": "Nav2 did not become ready"},
        {"mode": "a", "out": {"outcome": "reached", "sim_seconds": 3}, "back": {"sim_seconds": 5}, "returned": True},
    ]
    a = summary["summarize"](rows)["planners"]["a"]
    assert (a["trips"], a["returned"], a["setup_failures"], a["both_ways_home_shut"]) == (3, 1, 1, 1)


def test_retained_trips_match_their_summary():
    for series, first in (("series_1", 100), ("series_2", 200)):
        folder = ROOT / "results/door_trips" / series
        rows = [json.loads(line) for line in (folder / "trips.jsonl").read_text().splitlines()]
        assert summary["summarize"](rows) == json.loads((folder / "summary.json").read_text())
        seeds = {mode: sorted(r["seed"] for r in rows if r["mode"] == mode) for mode in ("history", "navfn")}
        assert seeds["history"] == seeds["navfn"] == list(range(first, first + 15))
