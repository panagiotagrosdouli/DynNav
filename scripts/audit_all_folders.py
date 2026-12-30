#!/usr/bin/env python3
"""Read-only integrity inventory of every tracked repository path, by folder.

This does not execute experiments, import arbitrary research modules, or
certify runtime compatibility. Legacy parse failures are reported, not hidden.
"""
from __future__ import annotations

import argparse
import ast
import json
import subprocess
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

import tomllib
import yaml


def inventory(root: Path, paths: list[str]) -> dict:
    folders = defaultdict(Counter)
    findings = []
    packages = defaultdict(list)
    checked = Counter()
    for name in paths:
        path = root / name
        folder = str(Path(name).parent)
        for parent in (Path(folder), *Path(folder).parents):
            folders[str(parent)]["files"] += 1
        if path.is_symlink():
            checked["symlink"] += 1
            try:
                resolved = path.resolve(strict=True)
            except (OSError, RuntimeError):
                findings.append({"path": name, "kind": "broken or cyclic symlink"})
            else:
                if not resolved.is_relative_to(root.resolve()):
                    findings.append({"path": name, "kind": "external symlink"})
            continue
        if not path.is_file():
            findings.append({"path": name, "kind": "missing tracked file"})
            continue
        suffix = path.suffix.lower()
        checked[suffix or "(no extension)"] += 1
        try:
            if suffix == ".py":
                ast.parse(path.read_bytes(), filename=name)
            elif suffix == ".json":
                json.loads(path.read_text(encoding="utf-8"))
            elif suffix in {".yaml", ".yml"}:
                list(yaml.safe_load_all(path.read_text(encoding="utf-8")))
            elif suffix == ".toml":
                tomllib.loads(path.read_text(encoding="utf-8"))
            elif suffix in {".xml", ".sdf", ".urdf", ".xacro"}:
                document = ET.parse(path).getroot()
                if path.name == "package.xml":
                    package = document.findtext("name")
                    if not package:
                        raise ValueError("missing ROS package name")
                    packages[package].append(name)
            else:
                continue
            folders[folder]["parsed_direct_files"] += 1
        except (OSError, UnicodeError, SyntaxError, ValueError, TypeError, ET.ParseError, yaml.YAMLError) as exc:
            findings.append({"path": name, "kind": "parse error", "detail": str(exc)})
    for name, manifests in sorted(packages.items()):
        if len(manifests) > 1:
            findings.append({"path": manifests[0], "kind": "duplicate ROS package name across workspaces",
                             "detail": name, "related": manifests})
    for base in ("website", "apps/web", "vercel_app"):
        if not (root / base).is_dir():
            continue
        try:
            manifest = json.loads((root / base / "package.json").read_text(encoding="utf-8"))
            locked = json.loads((root / base / "package-lock.json").read_text(encoding="utf-8"))["packages"][""]
            for key in ("dependencies", "devDependencies", "optionalDependencies"):
                if manifest.get(key, {}) != locked.get(key, {}):
                    findings.append({"path": base + "/package-lock.json", "kind": "npm manifest mismatch", "detail": key})
        except (OSError, ValueError, KeyError, TypeError) as exc:
            findings.append({"path": base, "kind": "npm manifest check failed", "detail": str(exc)})
    return {"tracked_files": len(paths), "folders": dict(sorted(folders.items())),
            "file_types": dict(checked), "ros_packages": dict(packages), "findings": findings,
            "scope": "Static parse and manifest checks only; JSON accepts legacy nonfinite constants; binary files are inventoried, not decoded."}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output", type=Path, default=Path("results/manifests/folder_integrity.json"))
    args = parser.parse_args()
    root = args.root.resolve()
    raw = subprocess.check_output(["git", "ls-files", "-z"], cwd=root)
    paths = sorted(p.decode("utf-8") for p in raw.split(b"\0") if p)
    report = inventory(root, paths)
    report["source_revision"] = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=root, text=True
    ).strip()
    output = root / args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Files: {report['tracked_files']}; folders: {len(report['folders'])}; findings: {len(report['findings'])}")
    for finding in report["findings"]:
        print(f"{finding['kind']}: {finding['path']} {finding.get('detail', '')}")
    # Separate historical diagnostics from canonical regression gates.
    critical = [f for f in report["findings"] if f["kind"] in {"missing tracked file", "npm manifest mismatch", "npm manifest check failed"}
                or (f["kind"] == "parse error" and f["path"].startswith((".github/workflows/", "dynnav/", "app/", "src/dynnav_dashboard/", "ros2_ws/src/")))]
    return int(bool(critical))


if __name__ == "__main__":
    raise SystemExit(main())
