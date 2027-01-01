"""Record where a generated result came from."""

from __future__ import annotations

import json
import platform
import subprocess
import sys
from collections.abc import Mapping
from datetime import datetime, timezone
from importlib import metadata
from pathlib import Path

KINDS = ("synthetic", "replayed", "simulated", "physical")
PACKAGES = ("dynnav", "numpy", "scipy", "pandas", "matplotlib", "PyYAML", "pydantic")


def _git(*arguments: str) -> str | None:
    """Ask git about the source tree of this package; ``None`` outside a clone."""
    try:
        run = subprocess.run(
            ["git", "-C", str(Path(__file__).resolve().parent), *arguments],
            capture_output=True,
            text=True,
            timeout=10,
            check=True,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return run.stdout.strip()


def _versions() -> dict[str, str]:
    found = {}
    for name in PACKAGES:
        try:
            found[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            continue
    return found


def collect(
    *,
    kind: str,
    config: Mapping[str, object],
    seed: int | None,
    trials: int,
    output: Path | str,
    dataset: str | None = None,
) -> dict[str, object]:
    """Describe a run: time, source revision, configuration, seed, environment and kind of evidence.

    ``kind`` is one of ``synthetic``, ``replayed``, ``simulated`` or ``physical``. Replayed
    and physical results must name their dataset.
    """
    if kind not in KINDS:
        raise ValueError(f"kind must be one of {KINDS}")
    if kind in ("replayed", "physical") and not dataset:
        raise ValueError(f"a {kind} result must name its dataset")
    if isinstance(trials, bool) or not isinstance(trials, int) or trials < 0:
        raise ValueError("trials must be a nonnegative integer")
    changes = _git("status", "--porcelain", "--untracked-files=no")
    return {
        "schema": 1,
        "created": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "kind": kind,
        "git_commit": _git("rev-parse", "HEAD"),
        "git_uncommitted_changes": None if changes is None else bool(changes),
        "command": [Path(sys.argv[0]).name, *sys.argv[1:]],
        "config": dict(config),
        "seed": seed,
        "trials": trials,
        "dataset": dataset,
        "output": str(output),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "packages": _versions(),
    }


def write(path: Path, record: Mapping[str, object]) -> None:
    """Write a record as readable JSON."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")


def protect(path: Path, *, overwrite: bool = False) -> None:
    """Refuse to replace a file that git tracks, because that is kept evidence."""
    if overwrite or not path.exists():
        return
    try:
        tracked = subprocess.run(
            ["git", "-C", str(path.resolve().parent), "ls-files", "--error-unmatch", path.name],
            capture_output=True,
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return
    if tracked.returncode == 0:
        raise FileExistsError(f"{path} is a kept result; choose another output or pass --overwrite")
