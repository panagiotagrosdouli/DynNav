"""Curated, read-only repository atlas for the full DynNav research programme.

Every listed entry is an existing file in a known public research directory.
No executable code is run and no credentials or raw datasets are displayed.
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE_BASE = "https://github.com/panagiotagrosdouli/DynNav/blob/main/"
TRACKS = {
    "Core navigation algorithms": ("dynnav", "src/dynnav", "src/dynnav_dashboard"),
    "Research contributions C01–C26 and beyond": ("contributions",),
    "Experiments and benchmarks": ("benchmarks", "research_experiments", "scripts"),
    "ROS 2 / Nav2 and robot integration": ("ros2_ws/src",),
    "Real maps and evidence protocols": ("dynnav/mapping", "docs"),
    "Configurations": ("configs",),
    "Websites and researcher tools": ("app", "website", "apps/web", "vercel_app"),
    "Scientific manuscript": ("paper",),
    "Reproducible CI": (".github/workflows",),
    "Retained results and summaries": ("results",),
}
# Deliberately do not expose binary/raw datasets, encrypted material or secrets.
EXTENSIONS = frozenset(
    {".py", ".md", ".yaml", ".yml", ".json", ".toml", ".tex", ".tsx", ".ts", ".sh", ".cpp", ".hpp", ".h", ".xml"}
)
IGNORE_PARTS = frozenset({".git", ".venv", "__pycache__", "node_modules", ".next", "secrets", "private", "raw"})
MAX_FILES_PER_SECTION = 2500


def _allowed(path: Path, root: Path) -> bool:
    relative = path.relative_to(root)
    if any(part.lower() in IGNORE_PARTS for part in relative.parts):
        return False
    if path.name.startswith(".env") or "secret" in path.name.lower():
        return False
    return path.suffix.lower() in EXTENSIONS


def inventory(root: Path = ROOT) -> dict[str, list[str]]:
    """Return deterministic repo-relative paths, omitting symlinks and hidden secrets."""
    root = root.resolve()
    groups: dict[str, list[str]] = {}
    for section, directories in TRACKS.items():
        entries: set[str] = set()
        for directory in directories:
            base = root / directory
            if not base.is_dir() or base.is_symlink():
                continue
            for path in base.rglob("*"):
                if path.is_symlink() or not path.is_file() or not _allowed(path, root):
                    continue
                entries.add(path.relative_to(root).as_posix())
                if len(entries) >= MAX_FILES_PER_SECTION:
                    break
        groups[section] = sorted(entries)
    return groups


def github_url(relative_path: str) -> str:
    """Only accept paths already constrained to the repository, no URL escapes."""
    from urllib.parse import quote

    path = Path(relative_path)
    if path.is_absolute() or ".." in path.parts or not relative_path or "\\" in relative_path:
        raise ValueError("invalid repository-relative path")
    return SOURCE_BASE + quote(path.as_posix(), safe="/")
