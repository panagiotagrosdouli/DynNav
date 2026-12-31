"""Write every number, table and figure of the paper from the retained results.

python paper/hazard_interaction/make_assets.py          # write generated/
python paper/hazard_interaction/make_assets.py --check  # fail if generated/ is stale
"""

from __future__ import annotations

import argparse
import csv
import gzip
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = HERE / "generated"
STUDY = "results/hazard_interaction/summary.json"
GAZEBO = "results/hazard_interaction/gazebo/summary.json"
BUILDINGS = "results/hazard_interaction/buildings.csv.gz"
EPISODES = "results/hazard_interaction/gazebo/episodes.jsonl"
MAP_NAMES = {
    "ecss_corridor": "Corridor (recorded)",
    "small_office": "Office",
    "hospital": "Hospital",
    "warehouse": "Warehouse",
    "depot": "Depot",
}


def load() -> tuple[dict, dict]:
    study = json.loads((ROOT / STUDY).read_text())
    gazebo = json.loads((ROOT / GAZEBO).read_text())
    if study["split"] != "final" or study["scale"] != 1.0 or gazebo["split"] != "final":
        raise SystemExit("the paper uses final results only")
    return study["results"], gazebo


def macros(r: dict, g: dict) -> dict[str, tuple[str, str]]:
    """Macro name -> (text, where it comes from)."""
    out: dict[str, tuple[str, str]] = {}

    def add(name: str, value, source: str, form: str = "d") -> None:
        text = format(value, form)
        out[name] = (f"\\ensuremath{{{text}}}" if text.startswith("-") else text, source)

    for key, word in (("H1", "One"), ("H2", "Two"), ("H3", "Three"), ("H4", "Four")):
        row, at = r["primary"][key], f"{STUDY}#results.primary.{key}"
        add(f"H{word}Diff", row["mean_difference"], f"{at}.mean_difference", ".3f" if key != "H4" else ".2f")
        for end, value in zip(("Low", "High"), row["ci95"], strict=True):
            add(f"H{word}{end}", value, f"{at}.ci95", ".3f" if key != "H4" else ".2f")
        add(f"H{word}Worlds", row["worlds"], f"{at}.worlds")
        add(f"H{word}Better", row["better"], f"{at}.better")
        add(f"H{word}Worse", row["worse"], f"{at}.worse")
        out[f"H{word}Verdict"] = (row["verdict"], f"{at}.verdict")
        p = row["p_holm"]
        out[f"H{word}P"] = ("$<0.001$" if p < 0.001 else f"${p:.3f}$", f"{at}.p_holm")
    one = r["primary"]["H1"]
    add(
        "GainWhenNeeded",
        one["mean_difference"] * one["worlds"] / one["better"],
        f"{STUDY}#results.primary.H1: mean_difference*worlds/better",
        ".2f",
    )
    checks = r["checks"]
    add("CheckedWorlds", checks["worlds"], f"{STUDY}#results.checks.worlds", ",d")
    add("TreeWorlds", checks["tree_worlds"], f"{STUDY}#results.checks.tree_worlds")
    violations = checks["tree_worlds_with_regret"] + checks["regret_above_certificate"] + checks["bound_above_optimum"]
    add("Violations", violations, f"{STUDY}#results.checks: sum of the three violation counts")
    suite, at = r["suite96"]["8"], f"{STUDY}#results.suite96.8"
    for name, key in (
        ("Shortest", "shortest"),
        ("Field", "fixed_field"),
        ("Soft", "history_soft"),
        ("Memoryless", "memoryless"),
        ("History", "history"),
    ):
        add(f"Suite{name}Fail", 1.0 - suite[f"{key}_return"], f"1 - {at}.{key}_return", ".3f")
        add(f"Suite{name}Len", suite[f"{key}_length"], f"{at}.{key}_length", ".2f")
    four = r["suite96"]["4"]
    add("SuiteFourFail", 1.0 - four["memoryless_return"], f"1 - {STUDY}#results.suite96.4.memoryless_return", ".3f")
    add("SuiteFourLen", four["memoryless_length"], f"{STUDY}#results.suite96.4.memoryless_length", ".2f")
    add(
        "SuiteNeeded",
        sum(v["history_needed"] for v in r["suite96"].values()),
        f"{STUDY}#results.suite96.*.history_needed",
    )
    add("SuiteCertified", suite["certified_without_history"], f"{at}.certified_without_history")
    remote = r["buildings"]["remote/0.25"]
    at = f"{STUDY}#results.buildings.remote/0.25"
    add("PeakNeededPct", 100 * remote["history_needed_share"], f"{at}.history_needed_share", ".1f")
    add("PeakNeededLow", 100 * remote["history_needed_ci95"][0], f"{at}.history_needed_ci95", ".1f")
    add("PeakNeededHigh", 100 * remote["history_needed_ci95"][1], f"{at}.history_needed_ci95", ".1f")
    add("PeakMaxRegret", remote["max_regret_steps"], f"{at}.max_regret_steps", ".1f")
    cells = r["buildings"].values()
    add("BuildingWorlds", sum(c["worlds"] for c in cells), f"{STUDY}#results.buildings.*.worlds", ",d")
    add("BuildingNeeded", sum(c["history_needed"] for c in cells), f"{STUDY}#results.buildings.*.history_needed")
    share = sum(c["certified_without_history"] for c in cells) / sum(c["worlds"] for c in cells)
    add("BuildingCertPct", 100 * share, f"{STUDY}#results.buildings.*.certified_without_history", ".1f")
    maps = r["maps"].values()
    add("MapNeeded", sum(m["history_needed"] for m in maps), f"{STUDY}#results.maps.*.history_needed")
    add("MapShortest", sum(m["shortest_optimal"] for m in maps), f"{STUDY}#results.maps.*.shortest_optimal")
    add(
        "MapCertified",
        sum(m["certified_without_history"] for m in maps),
        f"{STUDY}#results.maps.*.certified_without_history",
    )
    for count, word in (("0", "Zero"), ("10", "Ten"), ("100", "Hundred")):
        row, at = r["learned"][count], f"{STUDY}#results.learned.{count}"
        for name in ("shortest", "memoryless", "history"):
            add(f"Learn{word}{name.capitalize()}", row[name], f"{at}.{name}", ".2f")
    big, at = r["scaling"]["10"], f"{STUDY}#results.scaling.10"
    add("ScaleHazards", big["hazards"], f"{at}.hazards", ".0f")
    for name, key in (("Modular", "modular"), ("History", "history"), ("Blind", "history_blind")):
        add(f"Scale{name}Ms", big[key]["median_ms"], f"{at}.{key}.median_ms", ".0f")
        add(f"Scale{name}Max", big[key]["max_ms"], f"{at}.{key}.max_ms", ".0f")
    drawn, at = r["drawn_closures"], f"{STUDY}#results.drawn_closures"
    for name in ("shortest", "memoryless", "history"):
        add(f"Drawn{name.capitalize()}Obs", drawn[name]["observed"], f"{at}.{name}.observed", ".3f")
        add(f"Drawn{name.capitalize()}Calc", drawn[name]["computed"], f"{at}.{name}.computed", ".3f")
    add("GzEpisodes", g["episodes"], f"{GAZEBO}#episodes")
    add("GzAgree", g["model_and_physics_agree"], f"{GAZEBO}#model_and_physics_agree")
    add("GzReached", g["reached_goal"], f"{GAZEBO}#reached_goal")
    for name in ("shortest", "memoryless", "history"):
        row = g["planners"][name]
        add(f"Gz{name.capitalize()}Back", row["returned"], f"{GAZEBO}#planners.{name}.returned")
        add(f"Gz{name.capitalize()}Expected", row["expected_share"], f"{GAZEBO}#planners.{name}.expected_share", ".2f")
    with gzip.open(ROOT / BUILDINGS, "rt", newline="") as stream:
        worlds = list(csv.DictReader(stream))
    for name in ("modular", "cautious"):
        wrong = sum(float(row[f"{name}_j"]) - float(row["history_j"]) > 1e-9 for row in worlds)
        add(f"{name.capitalize()}Wrong", wrong, f"{BUILDINGS}: rows with {name}_j > history_j")
    drives = {}
    for line in (ROOT / EPISODES).read_text().splitlines():
        episode = json.loads(line)
        drives[episode["seed"], json.dumps(episode["trace"])] = episode["returned"]
    add("GzDistinct", len(drives), f"{EPISODES}: distinct (seed, trace)")
    add("GzStuck", sum(not returned for returned in drives.values()), f"{EPISODES}: distinct drives not returned")
    add("GzPerPlanner", g["planners"]["history"]["episodes"], f"{GAZEBO}#planners.history.episodes")
    return out


def table(header: str, rows: list[str], columns: str) -> str:
    return "\n".join(
        [
            f"\\begin{{tabular}}{{{columns}}}",
            "\\toprule",
            header + " \\\\",
            "\\midrule",
            *rows,
            "\\bottomrule",
            "\\end{tabular}",
            "",
        ]
    )


def tables(r: dict) -> dict[str, str]:
    out = {}
    rows = []
    for mechanism, word in (("self", "Own door"), ("remote", "Other door")):
        for loops in ("0.0", "0.1", "0.25", "0.5", "1.0"):
            c = r["buildings"][f"{mechanism}/{loops}"]
            rows.append(
                f"{word if loops == '0.0' else ''} & {loops} & {c['shortest_return']:.3f} & "
                f"{c['memoryless_return']:.3f} & {c['history_return']:.3f} & {c['history_needed']} & "
                f"{c['max_regret_steps']:.1f} & {c['certified_without_history']} \\\\"
            )
        if mechanism == "self":
            rows.append("\\midrule")
    out["table_buildings.tex"] = table(
        "Closure & Loops & Shortest & Memoryless & History & Needed & Max.\\ regret & Certified", rows, "llrrrrrr"
    )
    rows = [
        f"{MAP_NAMES[name]} & {m['shortest_return']:.3f} & {m['memoryless_return']:.3f} & {m['history_return']:.3f} & "
        f"{m['history_needed']} & {m['certified_without_history']} \\\\"
        for name, m in r["maps"].items()
    ]
    out["table_maps.tex"] = table("Map & Shortest & Memoryless & History & Needed & Certified", rows, "lrrrrr")
    rows = []
    for key, text in (
        ("H1", "History $-$ memoryless, buildings"),
        ("H2", "Memoryless $-$ shortest, buildings"),
        ("H3", "History $-$ memoryless, maps"),
        ("H4", "Shortest $-$ memoryless, learned (steps)"),
    ):
        t = r["primary"][key]
        digits = 2 if key == "H4" else 3
        p = "$<0.001$" if t["p_holm"] < 0.001 else f"{t['p_holm']:.3f}"
        rows.append(
            f"{key} & {text} & {t['mean_difference']:.{digits}f} & "
            f"[{t['ci95'][0]:.{digits}f}, {t['ci95'][1]:.{digits}f}] & {p} & "
            f"{t['smallest_effect_of_interest']} & {t['verdict']} \\\\"
        )
    out["table_primary.tex"] = table("& Difference & Mean & 95\\% interval & $p$ & Useful & Verdict", rows, "llrrrrl")
    lines = ["loops,self,selflow,selfhigh,remote,remotelow,remotehigh"]
    for loops in ("0.0", "0.1", "0.25", "0.5", "1.0"):
        values = [loops]
        for mechanism in ("self", "remote"):
            c = r["buildings"][f"{mechanism}/{loops}"]
            share, (low, high) = 100 * c["history_needed_share"], (100 * v for v in c["history_needed_ci95"])
            values += [f"{share:.3f}", f"{share - low:.3f}", f"{high - share:.3f}"]
        lines.append(",".join(values))
    out["figure_needed.csv"] = "\n".join(lines) + "\n"
    lines = ["n,position,shortest,memoryless,history"]
    for position, (count, row) in enumerate(r["learned"].items()):
        lines.append(f"{count},{position},{row['shortest']:.4f},{row['memoryless']:.4f},{row['history']:.4f}")
    out["figure_learned.csv"] = "\n".join(lines) + "\n"
    return out


def build() -> dict[str, str]:
    r, g = load()
    numbers = macros(r, g)
    files = tables(r)
    files["numbers.tex"] = "".join(f"\\newcommand{{\\{name}}}{{{text}}}\n" for name, (text, _) in numbers.items())
    files["provenance.json"] = (
        json.dumps({n: {"text": t, "source": s} for n, (t, s) in numbers.items()}, indent=1) + "\n"
    )
    return files


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true")
    files = build()
    if parser.parse_args().check:
        stale = [name for name, text in files.items() if not (OUT / name).is_file() or (OUT / name).read_text() != text]
        if stale:
            sys.exit(f"stale: {stale}")
        print(f"{len(files)} generated files match the results")
        return
    OUT.mkdir(exist_ok=True)
    for name, text in files.items():
        (OUT / name).write_text(text)


if __name__ == "__main__":
    main()
