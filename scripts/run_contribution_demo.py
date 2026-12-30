#!/usr/bin/env python3
"""Run a historical contribution script against the inputs retained in this repository.

Older scripts read CSV, NPZ or PT files from the current directory. This runner
works in a separate output folder and copies in each input only when the script
reports it missing. Some scripts write next to their own source instead; their
contribution folder is therefore snapshotted, and anything the script changed or
created there is moved to the output folder and the original restored.
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MISSING_FILE = re.compile(r"([\w.-]+\.(?:csv|npz|npy|pt|json))")
MAX_INPUTS = 12


def find_input(name: str, script: Path) -> Path | None:
    """Find a retained file by name, preferring the script's own contribution."""
    tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT, text=True).split("\0")
    matches = [ROOT / path for path in tracked if Path(path).name == name]
    own = script.relative_to(ROOT).parts[:2]
    matches.sort(key=lambda path: (path.relative_to(ROOT).parts[:2] != own, str(path)))
    return matches[0] if matches else None


def snapshot(folder: Path) -> dict[Path, bytes]:
    return {path: path.read_bytes() for path in folder.rglob("*") if path.is_file() and "__pycache__" not in path.parts}


def restore(folder: Path, before: dict[Path, bytes], out_dir: Path) -> None:
    after = snapshot(folder)
    for path, content in after.items():
        if before.get(path) == content:
            continue
        target = out_dir / "contribution" / path.relative_to(folder)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
        print(f"output: {target}", flush=True)
        if path in before:
            path.write_bytes(before[path])
        else:
            path.unlink()
    for path in before.keys() - after.keys():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(before[path])


def run(script: Path, out_dir: Path, extra: list[str], timeout: int) -> int:
    out_dir.mkdir(parents=True, exist_ok=True)
    environment = {**os.environ, "MPLBACKEND": "Agg"}
    for _ in range(MAX_INPUTS + 1):
        result = subprocess.run(
            [sys.executable, str(script), *extra],
            cwd=out_dir, env=environment, capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL,
        )
        last_error = (result.stderr.strip().splitlines() or [""])[-1]
        if result.returncode and "FileNotFoundError" in last_error:
            wanted = [name for name in MISSING_FILE.findall(last_error) if not (out_dir / name).exists()]
            source = next((path for path in (find_input(name, script) for name in wanted) if path), None)
            if source:
                shutil.copy2(source, out_dir / source.name)
                print(f"input: {source.relative_to(ROOT)}", flush=True)
                continue
        print(result.stdout, end="")
        print(result.stderr, end="", file=sys.stderr)
        return result.returncode
    print("too many missing inputs", file=sys.stderr)
    return 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("script", type=Path)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--timeout", type=int, default=300)
    parser.add_argument("extra", nargs="*", help="arguments for the script, after --")
    args = parser.parse_args()
    script = args.script.resolve()
    if not script.is_file() or not script.is_relative_to(ROOT / "contributions"):
        parser.error("script must be a file under contributions/")
    folder = ROOT.joinpath(*script.relative_to(ROOT).parts[:2])
    out_dir = args.out_dir.resolve()
    if out_dir.is_relative_to(folder):
        parser.error("--out-dir must be outside the contribution folder")
    before = snapshot(folder)
    try:
        return run(script, out_dir, args.extra, args.timeout)
    finally:
        restore(folder, before, out_dir)


if __name__ == "__main__":
    raise SystemExit(main())
