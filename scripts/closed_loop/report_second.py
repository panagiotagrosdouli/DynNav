"""Turn the kept drives of the second series into results/closed_loop_second/RESULTS.md.

python scripts/closed_loop/report_second.py
"""

from __future__ import annotations

import json
from pathlib import Path

from report import chance, holm, mcnemar

ROOT = Path(__file__).resolve().parents[2]
TRIALS = ROOT / "results/closed_loop_second/trials.jsonl"
CASES = {
    ("C12", 0.0): "C12 · cross between two carts",
    ("C23", 0.03): "C23 · drive behind boxes, 3% wrong depth readings",
    ("C23", 0.3): "C23 · the same, 30% wrong depth readings",
}


def analyse(rows: list[dict]) -> dict:
    """Count finished drives and compare the contribution with both other methods, scene by scene."""
    table = {}
    for case in CASES:
        done = {(r["seed"], r["arm"]): bool(r["done"]) for r in rows if (r["id"], r["wrong"]) == case}
        seeds = sorted({seed for seed, _ in done})
        table[case] = {arm: sum(done[s, arm] for s in seeds) for arm in ("plain", "simple", "own")}
        table[case]["scenes"] = len(seeds)
        for other in ("plain", "simple"):
            better = sum(done[s, "own"] and not done[s, other] for s in seeds)
            worse = sum(done[s, other] and not done[s, "own"] for s in seeds)
            table[case][f"p_{other}"] = mcnemar(better, worse)
    for other in ("plain", "simple"):
        for case, p in holm({c: table[c][f"p_{other}"] for c in CASES}).items():
            own, rival = table[case]["own"], table[case][other]
            word = "no difference shown" if p >= 0.05 else "better" if own > rival else "worse"
            table[case][f"against_{other}"] = f"{word}, p {'' if p < 0.001 else '= '}{chance(p)}"
    return table


def results(table: dict, broken: int) -> str:
    """Write the table; the reading of it is in the README next to it."""
    lines = [
        "# Second series for C12 and C23",
        "",
        f"{3 * sum(t['scenes'] for t in table.values()):,} drives in Gazebo. Every scene was driven three times, once with "
        "each method. [Protocol](../../scripts/closed_loop/protocol_second.yaml), committed before the first drive. "
        "[What it means](README.md).",
        "",
        "| Job | Plain | Simple method | Contribution | Against plain | Against simple |",
        "|---|---:|---:|---:|---|---|",
    ]
    for case, name in CASES.items():
        t = table[case]
        counts = " | ".join(f"{t[arm]}/{t['scenes']}" for arm in ("plain", "simple", "own"))
        lines.append(f"| {name} | {counts} | {t['against_plain']} | {t['against_simple']} |")
    lines += ["", f"Drives that broke: {broken}. All drives: [trials.jsonl](trials.jsonl).", ""]
    return "\n".join(lines)


def main() -> None:
    """Rebuild the page from the kept drives."""
    rows = [json.loads(line) for line in TRIALS.read_text().splitlines()]
    TRIALS.with_name("RESULTS.md").write_text(results(analyse(rows), sum("error" in r for r in rows)))


if __name__ == "__main__":
    main()
