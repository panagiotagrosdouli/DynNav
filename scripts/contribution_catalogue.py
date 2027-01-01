#!/usr/bin/env python3
"""Check the contribution catalogue and write docs/CONTRIBUTION_CATALOGUE.md.

    python scripts/contribution_catalogue.py            # write the page
    python scripts/contribution_catalogue.py --check    # fail if an entry is wrong or the page is old
"""

from __future__ import annotations

import argparse
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
KINDS = {
    "implementation": "Runs its own method",
    "simulation": "Produces test conditions",
    "theory": "Definitions and proofs, no robot program",
}
PAGE = ROOT / "docs/CONTRIBUTION_CATALOGUE.md"


def _read(path: str) -> dict:
    return yaml.safe_load((ROOT / path).read_text(encoding="utf-8"))


def load() -> tuple[list[dict], list[str]]:
    """Join interfaces, registry and smoke experiments; return the rows and every error."""
    interfaces = _read("configs/contributions/interfaces.yaml")["contributions"]
    registry = {r["id"]: r for r in _read("configs/contributions/registry.yaml")["contributions"]}
    demos = {r["contribution_id"]: r for r in _read("configs/contributions/experiments.yaml")["experiments"]}
    rows, errors = [], []
    expected = [f"C{i:02d}" for i in range(1, 28)]
    if list(interfaces) != expected:
        errors.append("interfaces must list C01 to C27 in order")
    for name, item in interfaces.items():
        theory = item.get("kind") == "theory"
        directory = Path(item["code"]).parts[1]
        if item.get("kind") not in KINDS:
            errors.append(f"{name}: unknown kind {item.get('kind')!r}")
        for field in ("inputs", "outputs"):
            if not str(item.get(field, "")).strip():
                errors.append(f"{name}: no {field}")
        if not (ROOT / item["code"]).exists():
            errors.append(f"{name}: missing {item['code']}")
        if not (ROOT / "contributions" / directory / "README.md").is_file():
            errors.append(f"{name}: no README")
        if not any((ROOT / "contributions" / directory / "tests").glob("test_*.py")):
            errors.append(f"{name}: no test")
        if theory:
            if name in registry or name in demos:
                errors.append(f"{name}: theory must not be registered as a robot program")
        elif name not in registry or registry[name]["directory"] != f"contributions/{directory}":
            errors.append(f"{name}: the registry names another directory")
        elif name not in demos or not (ROOT / demos[name]["runner"]).is_file():
            errors.append(f"{name}: no smoke experiment")
        title = registry[name]["title"] if name in registry else "Recoverability Theory"
        rows.append({"id": name, "title": title, "directory": directory, **item})
    return rows, errors


def page(rows: list[dict]) -> str:
    """The catalogue as Markdown."""
    lines = [
        "# Contribution catalogue",
        "",
        "What each contribution takes in, what it returns and how to try it. Results are in the "
        "[study in simulation](../results/replicated_c01_c26/RESULTS.md) and the "
        "[drives in Gazebo](../results/closed_loop/RESULTS.md).",
        "",
        "Try one, for example C05. This runs a small synthetic experiment and writes a CSV file:",
        "",
        "```bash",
        "python scripts/run_contribution_suite.py --only C05 --output-dir /tmp/dynnav-demo",
        "```",
        "",
        "| ID | Contribution | Kind | Input | Output | Also needs |",
        "|---|---|---|---|---|---|",
    ]
    for r in rows:
        link = f"[{r['title']}](../contributions/{r['directory']}/README.md)"
        code = f"[{r['kind']}](../{r['code']})"
        lines.append(f"| {r['id']} | {link} | {code} | {r['inputs']} | {r['outputs']} | {r.get('needs', '–')} |")
    lines += ["", "**Kinds**", ""]
    lines += [f"- **{kind}**: {text}" for kind, text in KINDS.items()]
    lines += [
        "",
        "No contribution has been tested on a physical robot by this project.",
        "",
        "This page is written by `scripts/contribution_catalogue.py` from `configs/contributions/interfaces.yaml`.",
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    """Command line."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    rows, errors = load()
    if args.check and (not PAGE.is_file() or PAGE.read_text(encoding="utf-8") != page(rows)):
        errors.append("docs/CONTRIBUTION_CATALOGUE.md is out of date")
    if errors:
        raise SystemExit("\n".join(errors))
    if not args.check:
        PAGE.write_text(page(rows), encoding="utf-8")
    print(f"{len(rows)} contributions are complete")


if __name__ == "__main__":
    main()
