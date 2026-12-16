"""Verify retained plot data and selected manuscript claims without rerunning trials."""
from __future__ import annotations

import csv
from decimal import Decimal, ROUND_HALF_UP
import hashlib
import json
import math
from pathlib import Path
import random
import re
from statistics import mean

ROOT = Path(__file__).resolve().parent


def require(condition, message):
    if not condition:
        raise ValueError(message)


def rounded(value, places):
    return str(Decimal(str(value)).quantize(Decimal(1).scaleb(-places),
                                           rounding=ROUND_HALF_UP))


def close(a, b):
    return math.isclose(a, b, rel_tol=0, abs_tol=1e-10)


def csv_rows(root, name, columns):
    with (root / name).open(newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream)
        require(reader.fieldnames == columns, f"{name}: unexpected columns")
        rows = list(reader)
    require(all(set(row) == set(columns) and all(v is not None for v in row.values())
                for row in rows), f"{name}: malformed row")
    return rows


def failure_count(value, trials):
    rate = Decimal(value)
    require(rate.is_finite() and 0 <= rate <= 1, "Invalid failure rate")
    count = rate * trials
    require(count == count.to_integral_value(), "Rate is not on the frozen trial grid")
    return int(count)


def primary_bootstrap(pairs, trials, seed, expected):
    """Replay the frozen scenario-level percentile bootstrap from integer counts."""
    require(seed == 20260925, "Frozen bootstrap seed changed")
    # Match the source experiment's sorted scenario order and subtraction.
    deltas = [b / trials - a / trials for a, b in
              (pairs[key] for key in sorted(pairs))]
    rng = random.Random(seed)
    resamples = 10000
    estimates = sorted(mean(rng.choices(deltas, k=len(deltas)))
                       for _ in range(resamples))
    tail = (1.0 - 0.95) / 2.0
    low = estimates[int(tail * resamples)]
    high = estimates[int((1.0 - tail) * resamples) - 1]
    require(len(expected) == 2 and close(low, expected[0])
            and close(high, expected[1]), "Primary bootstrap interval mismatch")
    return [low, high]


def primary_data(root, manifest):
    m = manifest["reviewer_measurement_expansion"]
    n, trials = m["scenario_count"], m["paired_execution_seeds_per_scenario"]
    require(type(n) is int and n == 96 and type(trials) is int and trials == 250,
            "Frozen primary protocol changed")
    require(m["trials_per_planner"] == n * trials, "Incorrect trial denominator")
    pairs = {}
    for kind in ("tied", "improved"):
        for row in csv_rows(root, f"unavoidable_scenario_{kind}.csv",
                            ["scenario", "state_only_fail", "history_fail"]):
            key = row["scenario"]
            require(key not in pairs, "Duplicate scenario")
            a, b = (failure_count(row[k], trials) for k in ("state_only_fail", "history_fail"))
            require((a == b if kind == "tied" else b < a), "Incorrect plot partition")
            pairs[key] = (a, b)
    require(set(pairs) == {f"frozen_{i:02d}" for i in range(n)}, "Scenario coverage mismatch")
    ranked = csv_rows(root, "unavoidable_difference_ranked.csv",
                      ["rank", "scenario", "risk_difference"])
    require(len(ranked) == n and {r["scenario"] for r in ranked} == set(pairs),
            "Ranked figure coverage mismatch")
    previous = Decimal("-Infinity")
    for i, row in enumerate(ranked, 1):
        a, b = pairs[row["scenario"]]
        value = Decimal(row["risk_difference"])
        require(value.is_finite() and row["rank"] == str(i) and previous <= value
                and value == Decimal(b-a)/trials, "Incorrect ranked difference")
        previous = value
    base = sum(a for a, _ in pairs.values())
    history = sum(b for _, b in pairs.values())
    improved = sum(b < a for a, b in pairs.values())
    tied = sum(a == b for a, b in pairs.values())
    worse = n - improved - tied
    aggregate = m["aggregate"]
    effect = aggregate["history_vs_state_only_exact_scenario_risk_difference"]
    require(close(base/(n*trials), aggregate["state_only_exact"]["return_infeasible_rate"])
            and close(history/(n*trials), aggregate["history_exact"]["return_infeasible_rate"])
            and close((history-base)/(n*trials), effect["mean"]), "Primary aggregate mismatch")
    require(effect["sample_size"] == n and effect["improved_scenarios"] == improved
            and effect["nonworse_scenarios"] == improved+tied, "Primary scenario counts mismatch")
    interval = primary_bootstrap(pairs, trials, m["generator_seed"], effect["bootstrap_95"])
    return dict(scenarios=n, paired_seeds_per_scenario=trials, trials_per_planner=n*trials,
                bootstrap_95=interval,
                state_only_failures=base, history_failures=history, improved=improved,
                tied=tied, worse=worse, risk_difference=(history-base)/(n*trials))


def table_rows(tex, label):
    require(tex.count(r"\label{" + label + "}") == 1, f"Missing or duplicate table {label}")
    table = tex.split(r"\label{" + label + "}", 1)[1].split(r"\end{tabular}", 1)[0]
    rows = {}
    for line in table.splitlines():
        if "&" not in line or not line.rstrip().endswith(r"\\"):
            continue
        label_text, *cells = line.rstrip()[:-2].split("&")
        # Strip only the known presentation wrappers, not the signs or digits.
        cells = [re.sub(r"\\textbf\{([^{}]*)\}", r"\1", c).strip().strip("$") for c in cells]
        key = label_text.strip().split(" $")[0]
        require(key not in rows, f"Duplicate table row: {key}")
        rows[key] = cells
    return rows


def check_tables(tex, manifest, counts):
    m = manifest["reviewer_measurement_expansion"]
    a, b = (m["aggregate"][k] for k in ("state_only_exact", "history_exact"))
    rows = table_rows(tex, "tab:primary-unavoidable")
    for label, field, places in (
        ("Return-infeasibility", "return_infeasible_rate", 4),
        ("Exact return", "mean_final_exact_return_probability", 4),
        ("Path length", "mean_path_length", 2),
        ("Activated hazards", "mean_activated_closure_count", 2),
    ):
        delta = Decimal(str(b[field])) - Decimal(str(a[field]))
        d = rounded(delta, places)
        expected = [rounded(a[field], places), rounded(b[field], places),
                    "+"+d if delta > 0 else d]
        require(rows.get(label) == expected, f"Primary table mismatch: {label}: {expected}")
    n, improved, tied, worse = (counts[k] for k in ("scenarios", "improved", "tied", "worse"))
    require(f"{improved}/{n} scenarios improve, {tied}/{n} tie, and {worse}/{n} worsen" in tex,
            "Primary table caption count mismatch")
    effect = m["aggregate"]["history_vs_state_only_exact_scenario_risk_difference"]
    low, high = effect["bootstrap_95"]
    require(f"[{rounded(low,4)},{rounded(high,4)}]" in tex, "Primary interval mismatch")
    require(f"coordinates {{({rounded(a['return_infeasible_rate'],5)},{rounded(b['return_infeasible_rate'],5)})}}" in tex,
            "Figure aggregate marker mismatch")
    timings = m["repeated_timing_distributions"]
    rows = table_rows(tex, "tab:scaling")
    for name, key, places in (("Shortest augmented", "shortest_augmented", 3),
                               ("History cut", "history_cut", 2),
                               ("History exact", "history_exact", 2)):
        t = timings["planner_6_modules"][key]
        expected = [str(t["nodes_expanded"]), str(t["path_length"]),
                    rounded(t["median_ms"], places), rounded(t["p95_ms"], places)]
        require(rows.get(name) == expected, f"Scaling table mismatch: {name}")
    phase = manifest["analytic_phase_boundary"]
    require(f"Across {phase['trials']} combinations" in tex
            and f"all {phase['route_choice_matches']} cases" in tex,
            "Analytic phase count mismatch")
    gazebo = manifest["gazebo_release_candidate_probe"]
    require(gazebo["total_trials"] == gazebo["valid_trials"] == sum(gazebo["navigation_success"].values())
            and all(x == gazebo["repetitions_per_planner"] for x in gazebo["navigation_success"].values()),
            "Gazebo receipt counts mismatch")
    require("Gazebo evidence does not support comparative efficacy" in tex,
            "Gazebo interpretation boundary missing")


def check(root=ROOT):
    manifest = json.loads((root / "evidence_manifest.json").read_text(encoding="utf-8"))
    tex = (root / "main.tex").read_text(encoding="utf-8")
    counts = primary_data(root, manifest)
    check_tables(tex, manifest, counts)
    names = ("main.tex", "evidence_manifest.json", "unavoidable_scenario_tied.csv",
             "unavoidable_scenario_improved.csv", "unavoidable_difference_ranked.csv")
    return dict(passed=True, primary=counts,
                sha256={name: hashlib.sha256((root/name).read_bytes()).hexdigest() for name in names},
                scope="Retained CSV, scenario-level bootstrap replay and selected text/table consistency only; no new trials, raw paired-trial verification, bibliographic metadata review or acceptance claim.")


if __name__ == "__main__":
    print(json.dumps(check(), indent=2, allow_nan=False))
