#!/usr/bin/env python3
"""Run every contribution's own tests, one process per folder.

Separate processes are required: contributions reuse module names such as
``research`` and ``evaluate``, so a single pytest session would mix them up.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NO_TESTS_COLLECTED = 5


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", help="run folders whose name starts with this text, e.g. 04")
    parser.add_argument("--timeout", type=int, default=600, help="seconds allowed per folder")
    args = parser.parse_args()

    folders = sorted(
        path
        for path in (ROOT / "contributions").iterdir()
        if path.is_dir() and any(path.rglob("test_*.*")) and path.name.startswith(args.only or "")
    )
    if not folders:
        parser.error("no contribution folder with tests matches --only")

    node = shutil.which("node")
    failed = []
    for folder in folders:
        commands = [[sys.executable, "-m", "pytest", "-q", "--tb=short", str(folder)]]
        node_tests = sorted(str(path) for path in folder.rglob("test_*.mjs"))
        if node_tests and node:
            commands.append([node, "--test", *node_tests])
        elif node_tests:
            print(f"{folder.name}: SKIPPED {len(node_tests)} JavaScript test files (node not found)")
        for command in commands:
            label = f"{folder.name} [{'node' if command[0] == node else 'pytest'}]"
            try:
                result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=args.timeout)
            except subprocess.TimeoutExpired:
                print(f"{label}: TIMEOUT after {args.timeout}s")
                failed.append(label)
                continue
            lines = result.stdout.strip().splitlines()
            passed = [line.split()[-1] for line in lines if line.startswith(("# pass", "ℹ pass"))]
            if result.returncode in (0, NO_TESTS_COLLECTED):
                print(f"{label}: {passed[0] + ' passed' if passed else lines[-1]}")
            else:
                failed.append(label)
                print(f"{label}: FAILED\n{result.stdout[-4000:]}{result.stderr[-2000:]}")
    print(f"{len(folders)} folders, {len(failed)} failures" + (": " + ", ".join(failed) if failed else ""))
    return int(bool(failed))


if __name__ == "__main__":
    raise SystemExit(main())
