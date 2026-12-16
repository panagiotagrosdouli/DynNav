"""Independent checks of arrival-before-charge and conservative resource accounting."""
import heapq
import random
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "contributions/06_energy_connectivity/code"))
from recharge_planner import BatteryConfig, energy_astar  # noqa: E402


def run(capacity, move_cost, length, stations=(), charge_rate=100, mode="recharge_aware"):
    return energy_astar(np.zeros((1, length + 1), dtype=int), (0, 0), (length, 0),
                        list(stations), BatteryConfig(capacity, move_cost, 0, charge_rate), mode=mode)


def test_station_cannot_finance_arrival():
    assert not run(1, 2, 1, [(1, 0)])["found"]
    assert run(2, 2, 1, [(1, 0)])["found"]


def test_gross_energy_and_exact_ledger():
    r = run(3, 1, 4, [(2, 0)])
    assert r["found"] and r["energy_used"] == 4
    assert r["quantized_energy_used"] == 4
    assert r["quantized_energy_charged"] == 2
    assert r["final_battery_lower_bound"] == 1
    assert r["recharge_stops"] == 1


def test_charge_amount_and_actual_events():
    assert not run(2, 1, 4, [(2, 0)], charge_rate=1)["found"]
    r = run(2, 1, 4, [(2, 0)], charge_rate=2)
    assert r["found"] and r["recharge_stops"] == 1
    assert run(4, 1, 4, [(2, 0)], mode="energy_optimal")["recharge_stops"] == 0
    assert run(4, 1, 4, [(2, 0)], charge_rate=0)["recharge_stops"] == 0
    assert run(0, 1, 4, mode="shortest")["energy_used"] == 0


def test_quantization_cannot_create_energy():
    assert not run(.1, .04, 3)["found"]
    assert not run(.19, .1, 2)["found"]
    assert run(.2, .1, 2)["found"]


def test_invalid_models():
    for capacity, move in ((-1, 1), (1, -1), (float('nan'), 1)):
        with pytest.raises(ValueError):
            run(capacity, move, 1)
    with pytest.raises(ValueError):
        run(1, 1, 1, mode="unknown")


def reference(grid, cap, costs, stations, charge):
    """Dijkstra on independently enumerated integer-energy states; no A* heuristic."""
    start = (0, 0, cap)
    queue = [(0, start)]
    best = {start: 0}
    while queue:
        d, (x, y, b) = heapq.heappop(queue)
        if d != best[(x, y, b)]:
            continue
        if (x, y) == (2, 2):
            return d
        for i, j in ((x+1, y), (x-1, y), (x, y+1), (x, y-1)):
            if not (0 <= i < 3 and 0 <= j < 3) or grid[j, i]:
                continue
            e = int(costs[j, i])
            if e > b:
                continue
            new = b - e
            if (i, j) in stations:
                new = min(cap, new + charge)
            state = (i, j, new)
            nd = d + 1 + e
            if nd < best.get(state, float('inf')):
                best[state] = nd
                heapq.heappush(queue, (nd, state))
    return None


def test_seeded_reference_dijkstra():
    for seed in range(100):
        rng = random.Random(seed)
        grid = np.array([[int(rng.random() < .15) for _ in range(3)] for _ in range(3)])
        grid[0, 0] = grid[2, 2] = 0
        risk = np.array([[rng.randrange(2) for _ in range(3)] for _ in range(3)])
        cap, charge = rng.randrange(1, 8), rng.randrange(4)
        stations = {(x, y) for y in range(3) for x in range(3)
                    if not grid[y, x] and rng.random() < .3}
        r = energy_astar(grid, (0, 0), (2, 2), list(stations),
                         BatteryConfig(cap, 1, 1, charge), risk_grid=risk)
        expected = reference(grid, cap, 1 + risk, stations, charge)
        assert r["found"] == (expected is not None)
        if r["found"]:
            assert r["path_length"] + r["energy_used"] == expected
            assert r["initial_battery_lower_bound"] - r["quantized_energy_used"] + r["quantized_energy_charged"] == r["final_battery_lower_bound"]


@pytest.mark.parametrize("stations", [((0, 0), (False, 0)), ((False, 0), (0, 0)),
                                      ((1, 0), (True, 0)), ((True, 0), (1, 0)),
                                      ((0, 0), (0.0, 0)), ((0.0, 0), (0, 0)),
                                      ((1, 0), (1.0, 0)), ((1.0, 0), (1, 0))])
def test_station_types_checked_before_deduplication(stations):
    with pytest.raises(ValueError):
        energy_astar(np.zeros((1, 3), dtype=int), (0, 0), (2, 0),
                     iter(stations), BatteryConfig())


def test_valid_duplicate_stations_and_generator():
    grid = np.zeros((1, 5), dtype=int)
    cfg = BatteryConfig(3, 1, 0, 100)
    one = energy_astar(grid, (0, 0), (4, 0), [(2, 0)], cfg)
    duplicate = energy_astar(grid, (0, 0), (4, 0), iter([(2, 0), (np.int64(2), 0)]), cfg)
    assert duplicate == one
