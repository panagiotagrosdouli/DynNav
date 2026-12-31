"""Reduce published occupancy maps to coarse grids for the interaction study.

The maps come from other projects (see maps/SOURCES.json). A coarse cell is free
when at least 90% of its pixels are known free; the largest connected part is kept.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

OUT = Path(__file__).parent / "maps"


def read_pgm(path: Path) -> np.ndarray:
    data = path.read_bytes()
    fields, position = [], 0
    while len(fields) < 4:
        end = data.index(b"\n", position)
        fields += data[position:end].split(b"#")[0].split()
        position = end + 1
    width, height = int(fields[1]), int(fields[2])
    if fields[0] != b"P5" or int(fields[3]) != 255:
        raise ValueError(f"unsupported map format: {path}")
    return np.frombuffer(data, np.uint8, width * height, position).reshape(height, width)


def coarse(image: np.ndarray, pixels: int, free_from: int) -> list[str]:
    rows, columns = (size // pixels for size in image.shape)
    blocks = (image[: rows * pixels, : columns * pixels] >= free_from).reshape(rows, pixels, columns, pixels)
    free = blocks.mean((1, 3)) >= 0.9
    seen, best = set(), set()
    for seed in map(tuple, np.argwhere(free).tolist()):
        if seed in seen:
            continue
        part, stack = {seed}, [seed]
        while stack:
            r, c = stack.pop()
            for near in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                if 0 <= near[0] < rows and 0 <= near[1] < columns and free[near] and near not in part:
                    part.add(near)
                    stack.append(near)
        seen |= part
        best = max(best, part, key=len)
    r0, r1 = min(r for r, _ in best), max(r for r, _ in best)
    c0, c1 = min(c for _, c in best), max(c for _, c in best)
    return ["".join("." if (r, c) in best else "#" for c in range(c0, c1 + 1)) for r in range(r0, r1 + 1)]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True, help="folder with the files named in SOURCES.json")
    root = parser.parse_args().root
    for name, source in json.loads((OUT / "SOURCES.json").read_text()).items():
        path = root / source["file"]
        if hashlib.sha256(path.read_bytes()).hexdigest() != source["sha256"]:
            raise SystemExit(f"{path} is not the pinned file")
        lines = coarse(read_pgm(path), source["pixels_per_cell"], source["free_from"])
        (OUT / f"{name}.txt").write_text("\n".join(lines) + "\n")
        print(name, len(lines[0]), "x", len(lines), sum(line.count(".") for line in lines), "free")


if __name__ == "__main__":
    main()
