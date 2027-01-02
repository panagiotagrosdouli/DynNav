"""Turn the kept drives of the third series into results/closed_loop_strong/RESULTS.md.

python scripts/closed_loop/report_strong.py
"""

from __future__ import annotations

import json
from pathlib import Path
from statistics import median

from report import MISSIONS, chance, holm, mcnemar

ROOT = Path(__file__).resolve().parents[2]
TRIALS = ROOT / "results/closed_loop_strong/trials.jsonl"
METHODS = {
    "C05": "Stop while anything in front is nearer than 1 m",
    "C06": "Nearest useful station when the battery will not last",
    "C08": "Average difference of wheels and gyro over one second",
    "C09": "One robot crosses at a time",
    "C10": "A quarter of full speed within 1.6 m",
    "C11": "The same answer must come twice",
    "C13": "One correction factor for each wheel",
    "C14": "Blame a slow wheel, otherwise the gyro",
    "C18": "Obstacles push the robot away",
    "C19": "Places in the order of the text",
    "C25": "Alarm when a scan loses 3% of its returns",
    "C26": "The offer with the middle cost",
}


def analyse(rows: list[dict]) -> dict[str, dict]:
    """Count finished drives for each mission and compare the two arms scene by scene."""
    table = {}
    for name in METHODS:
        mine = {(r["seed"], r["arm"]): r for r in rows if r["id"] == name}
        seeds = sorted({seed for seed, _ in mine})
        done = {key: bool(r["done"]) for key, r in mine.items()}
        both = [s for s in seeds if done[s, "own"] and done[s, "simple"]]
        better = sum(done[s, "own"] and not done[s, "simple"] for s in seeds)
        worse = sum(done[s, "simple"] and not done[s, "own"] for s in seeds)
        table[name] = {
            "scenes": len(seeds),
            **{arm: sum(done[s, arm] for s in seeds) for arm in ("simple", "own")},
            **{f"{arm}_s": median(mine[s, arm]["seconds"] for s in both) if both else None for arm in ("simple", "own")},
            "p": mcnemar(better, worse),
        }
    for name, p in holm({k: v["p"] for k, v in table.items()}).items():
        row = table[name]
        row["p_holm"] = p
        row["verdict"] = "not shown" if p >= 0.05 else "contribution" if row["own"] > row["simple"] else "simple method"
    return table


def results(table: dict[str, dict], broken: int) -> str:
    """Write the table; the reading of it is in the README next to it."""
    drives = 2 * sum(r["scenes"] for r in table.values())
    lines = [
        "# Twelve contributions against stronger simple methods",
        "",
        f"{drives:,} drives in Gazebo, the same scenes for both. [Protocol](../../scripts/closed_loop/protocol_strong.yaml), "
        "committed before the first drive. [What it means](README.md).",
        "",
        "| Robot | Job | Simple method | Done, simple | Done, contribution | Seconds, simple / contribution | p (Holm) | Better |",
        "|---|---|---|---:|---:|---:|---:|---|",
    ]
    for name, r in table.items():
        seconds = " / ".join("–" if r[key] is None else f"{r[key]:.0f}" for key in ("simple_s", "own_s"))
        lines.append(
            f"| {name} | {MISSIONS[name][2]} | {METHODS[name]} | {r['simple']}/{r['scenes']} | {r['own']}/{r['scenes']} | "
            f"{seconds} | {chance(r['p_holm'])} | {r['verdict']} |"
        )
    lines += [
        "",
        "Seconds are medians over the scenes that both finished. For C13 they are the length of the planned drive.",
        "",
        f"Drives that broke: {broken}. All drives: [trials.jsonl](trials.jsonl).",
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    """Rebuild the page from the kept drives."""
    rows = [json.loads(line) for line in TRIALS.read_text().splitlines()]
    table = analyse(rows)
    TRIALS.with_name("RESULTS.md").write_text(results(table, sum("error" in r for r in rows)))


if __name__ == "__main__":
    main()
