"""Worlds for the hazard-interaction study. Everything is a function of its seed."""

from __future__ import annotations

import random
from dataclasses import dataclass
from pathlib import Path

from dynnav.commitment_hazard import CommitmentClosure, CommitmentHazardModel
from dynnav.hazard_interaction import ReturnProblem
from dynnav.planners.grid_map import GridCell, GridMap

PROBABILITIES = (0.2, 0.5, 0.8)
MAPS = Path(__file__).parent / "maps"


@dataclass(frozen=True)
class World:
    name: str
    grid: GridMap
    start: GridCell
    goal: GridCell
    model: CommitmentHazardModel

    def problem(self, model: CommitmentHazardModel | None = None) -> ReturnProblem:
        return ReturnProblem(self.grid, frozenset({self.start}), self.goal, model or self.model)


def hazards(rng: random.Random, grid: GridMap, doors: list[GridCell], share: float, mechanism: str):
    """``self``: a door may close behind the robot. ``remote``: it may close another door."""
    source = [door for door in doors if rng.random() < share]
    if mechanism == "self":
        target = source
    elif mechanism == "remote":
        target = rng.sample(doors, len(source))
    else:
        raise ValueError(f"unknown mechanism: {mechanism}")
    closures = []
    for door, closed in zip(source, target, strict=True):
        probability = rng.choice(PROBABILITIES)
        closures += [CommitmentClosure((door, near), closed, probability) for near in grid.neighbors4(door)]
    return CommitmentHazardModel(tuple(closures))


def building(seed: int, *, loops: float, mechanism: str, share: float = 0.8, rooms: int = 5) -> World:
    """Square of 3x3 rooms: a random spanning tree of doors plus a share of the rest."""
    rng = random.Random(seed)
    pitch, size = 4, 4 * rooms + 1
    names = [(i, j) for i in range(rooms) for j in range(rooms)]
    free = {(pitch * i + a, pitch * j + b) for i, j in names for a in (1, 2, 3) for b in (1, 2, 3)}
    walls = [((i, j), (i + 1, j)) for i, j in names if i + 1 < rooms]
    walls += [((i, j), (i, j + 1)) for i, j in names if j + 1 < rooms]
    rng.shuffle(walls)
    parent = {name: name for name in names}

    def root(name):
        while parent[name] != name:
            name = parent[name]
        return name

    tree, spare = [], []
    for wall in walls:
        a, b = root(wall[0]), root(wall[1])
        (spare if a == b else tree).append(wall)
        parent[a] = b
    doors = []
    for (i, j), (k, _) in tree + [wall for wall in spare if rng.random() < loops]:
        offset = rng.choice((1, 2, 3))
        doors.append((pitch * k, pitch * j + offset) if k != i else (pitch * i + offset, pitch * (j + 1)))
    free.update(doors)
    grid = GridMap(size, size, frozenset((x, y) for x in range(size) for y in range(size) if (x, y) not in free))
    while True:
        a, b = rng.sample(names, 2)
        if abs(a[0] - b[0]) + abs(a[1] - b[1]) >= rooms - 1:
            break
    start, goal = ((pitch * i + 2, pitch * j + 2) for i, j in (a, b))
    return World(f"{mechanism}-{loops}-{seed}", grid, start, goal, hazards(rng, grid, doors, share, mechanism))


def passages(free: set[GridCell]) -> list[tuple[GridCell, ...]]:
    """Cross-sections of one to three free cells with walls at both ends."""
    found = []
    for x, y in sorted(free):
        for dx, dy in ((1, 0), (0, 1)):
            if (x - dx, y - dy) in free:
                continue
            line = [(x, y)]
            while len(line) < 4 and (line[-1][0] + dx, line[-1][1] + dy) in free:
                line.append((line[-1][0] + dx, line[-1][1] + dy))
            if len(line) < 4 and all((a + s * dy, b + s * dx) in free for a, b in line for s in (-1, 1)):
                found.append(tuple(line))
    return found


def mapped(name: str, seed: int, *, count: int = 14, spacing: int = 4, distance: int = 25) -> World:
    """A published map with doorways put into some of its narrow passages."""
    rng = random.Random(f"{name}-{seed}")
    lines = (MAPS / f"{name}.txt").read_text().split()
    free = {(x, y) for y, line in enumerate(lines) for x, mark in enumerate(line) if mark == "."}
    options = passages(free)
    rng.shuffle(options)
    doors: list[GridCell] = []
    for line in options:
        door = line[len(line) // 2]
        if len(doors) < count and all(abs(door[0] - x) + abs(door[1] - y) >= spacing for x, y in doors):
            doors.append(door)
            free -= set(line) - {door}
    size = (len(lines[0]), len(lines))
    walls = frozenset((x, y) for x in range(size[0]) for y in range(size[1]) if (x, y) not in free)
    grid = GridMap(*size, walls)
    open_floor = sorted(free - set(doors))
    while True:
        start, goal = rng.sample(open_floor, 2)
        reached, stack = {start}, [start]
        while stack:
            for near in grid.neighbors4(stack.pop()):
                if near not in reached:
                    reached.add(near)
                    stack.append(near)
        if goal in reached and abs(start[0] - goal[0]) + abs(start[1] - goal[1]) >= distance:
            break
    return World(f"{name}-{seed}", grid, start, goal, hazards(rng, grid, doors, 1.0, "remote"))
