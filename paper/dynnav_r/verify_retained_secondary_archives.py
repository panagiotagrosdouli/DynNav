"""Audit retained Reviewer P0, release-probe Gazebo and primary archive overlap."""
import argparse
import collections
import csv
import hashlib
import io
import json
import math
import random
import statistics
import zipfile
from pathlib import Path


DIGESTS = (
    "e065873facb23770ad7f0d667a9b70638fa67f95f2163e5695af741c6d0d7175",
    "e6dcb43fcbd725a3698d89bd5c6418099471c3321552123cfbadef894abef991",
    "0c9c9cf46f4fd81034f6e91381cd298b1ff0071d5658c50cada4a22afc624958",
)
CONTROLS = ("shortest", "state_only_exact", "state_only_single")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def close(a, b):
    return math.isclose(a, b, rel_tol=0, abs_tol=1e-10)


def binary(value):
    require(value in ("True", "False"), "Non-binary CSV outcome")
    return value == "True"


def checked_archive(path, digest):
    require(hashlib.sha256(path.read_bytes()).hexdigest() == digest,
            f"Archive digest mismatch: {path.name}")
    return zipfile.ZipFile(path)


def trial_rows(archive, directory):
    with io.TextIOWrapper(archive.open(f"{directory}/trials.csv"), encoding="utf-8") as f:
        return list(csv.DictReader(f))


def paired_effect(left, right, field, summary):
    a, b = [binary(r[field]) for r in left], [binary(r[field]) for r in right]
    require(len(a) == len(b), "Pair length mismatch")
    favorable = sum(x and not y for x, y in zip(a, b))
    unfavorable = sum(y and not x for x, y in zip(a, b))
    delta = statistics.mean(b) - statistics.mean(a)
    n = favorable + unfavorable
    p = min(1.0, 2 * sum(math.comb(n, k) for k in range(min(favorable, unfavorable) + 1)) / (2 ** n))
    require(summary["baseline_only_events"] == favorable and summary["proposed_only_events"] == unfavorable
            and summary["discordant_pairs"] == n and close(summary["risk_difference"], delta)
            and close(summary["baseline_rate"], statistics.mean(a))
            and close(summary["proposed_rate"], statistics.mean(b))
            and math.isclose(summary["mcnemar_exact_pvalue"], p, rel_tol=1e-10, abs_tol=0),
            "Paired summary mismatch")
    return favorable, unfavorable


def p0_group(archive, directory, scenario_field, scenarios, seed_count, planners, failure_field):
    rows = trial_rows(archive, directory)
    grouped = collections.defaultdict(dict)
    for r in rows:
        key = r[scenario_field], int(r["seed"])
        require(r["planner"] not in grouped[key], "Duplicate trial row")
        grouped[key][r["planner"]] = r
    require(set(grouped) == {(s, seed) for s in scenarios for seed in range(seed_count)},
            f"Scenario/seed coverage mismatch: {directory}")
    require(all(set(v) == set(planners) for v in grouped.values()), "Missing planner record")
    summary = json.loads(archive.read(f"{directory}/summary.json"))
    result = {}
    for scenario in scenarios:
        by_planner = {p: [grouped[scenario, seed][p] for seed in range(seed_count)] for p in planners}
        excluded = {"planner"}
        if directory == "geometric_heldout":
            # Both state-only controls explicitly lack this diagnostic in the retained CSV.
            excluded.add("final_return_probability")
            require(all(math.isnan(float(r["final_return_probability"])) for p in CONTROLS[1:]
                        for r in by_planner[p]), "Unexpected geometric control diagnostic")
            require(all(math.isfinite(float(r["final_return_probability"])) for p in ("shortest", "history_exact")
                        for r in by_planner[p]), "Missing geometric reference diagnostic")
        require(all(all({k: v for k, v in a.items() if k not in excluded} ==
                        {k: v for k, v in b.items() if k not in excluded}
                        for a, b in zip(by_planner["shortest"], by_planner[p]))
                    for p in CONTROLS[1:]), "Recorded control equivalence mismatch")
        rates = {}
        for p, sample in by_planner.items():
            rate = statistics.mean(binary(r[failure_field]) for r in sample)
            rec = summary[f"{p}:p={scenario}"] if directory == "commitment_execution" else summary[scenario][p]
            require(rec["trials"] == seed_count and close(rec[f"{failure_field}_rate"], rate)
                    and all(int(r["path_length"]) == rec["path_length"] and
                            int(r["activated_closure_count"]) == rec["activated_closure_count"] for r in sample),
                    "Per-planner summary mismatch")
            rates[p] = rate
        effects = summary["paired_binary_effects"][f"p={scenario}"] if directory == "commitment_execution" else summary[scenario]["paired_binary_effects_vs_shortest"]
        for p in planners:
            if p != "shortest":
                paired_effect(by_planner["shortest"], by_planner[p], failure_field, effects[p])
        result[scenario] = rates
    return rows, result


def expansion_strata(earlier, expanded):
    """Describe shared versus newly generated scenarios; not independent replication."""
    shared = {key[0] for key in earlier} & {key[0] for key in expanded}
    new = {key[0] for key in expanded} - shared
    if (len(shared), len(new)) != (24, 72):
        raise ValueError("Expansion scenario partition mismatch")
    result = {}
    for name, scenarios in (("shared_scenarios", shared), ("additional_scenarios", new)):
        paired = collections.Counter()
        differences = []
        for scenario in sorted(scenarios):
            counts = collections.Counter()
            for seed in range(250):
                values = tuple(expanded[scenario, str(seed), planner]["return_infeasible"]
                               for planner in ("state_only_exact", "history_exact"))
                if any(value not in ("True", "False") for value in values):
                    raise ValueError("Non-binary expansion outcome")
                counts[tuple(value == "True" for value in values)] += 1
            paired.update(counts)
            differences.append((counts[False, True] - counts[True, False]) / 250)
        result[name] = {
            "scenarios": len(scenarios), "paired_trials": 250 * len(scenarios),
            "state_only_failures": paired[True, True] + paired[True, False],
            "history_failures": paired[True, True] + paired[False, True],
            "risk_difference": statistics.mean(differences),
            "improved": sum(d < 0 for d in differences),
            "tied": sum(d == 0 for d in differences),
            "worsened": sum(d > 0 for d in differences),
            "state_only_only_fails": paired[True, False],
            "history_only_fails": paired[False, True],
        }
    return result


def audit(p0_path, gazebo_path, primary_path):
    with checked_archive(p0_path, DIGESTS[0]) as p0, checked_archive(gazebo_path, DIGESTS[1]) as gz, checked_archive(primary_path, DIGESTS[2]) as primary:
        require(all(z.testzip() is None for z in (p0, gz, primary)), "ZIP CRC mismatch")
        planners = CONTROLS + ("history_exact", "history_cut", "hard_return_0.9")
        hrows, homogeneous = p0_group(p0, "commitment_execution", "closure_probability", ("0.2", "0.5", "0.8"), 1000, planners, "irreversible_failure")
        erows, heterogeneous = p0_group(p0, "heldout_history_generalization", "scenario", ("low_to_high_6", "alternating_7", "mixed_8"), 500, planners, "irreversible_failure")
        grows, geometric = p0_group(p0, "geometric_heldout", "scenario", ("fork", "l_room", "chamber_two_trigger"), 500, CONTROLS + ("history_exact",), "irreversible_failure")
        scenarios = tuple(f"frozen_{i:02d}" for i in range(24))
        urows, unavoidable = p0_group(p0, "unavoidable_history", "scenario", scenarios, 500, CONTROLS + ("history_exact",), "return_infeasible")
        require([homogeneous[p]["shortest"] for p in ("0.2", "0.5", "0.8")] == [0.512, 0.881, 0.992], "Homogeneous manifest mismatch")
        require([heterogeneous[s]["shortest"] for s in ("low_to_high_6", "alternating_7", "mixed_8")] == [0.992, 0.998, 1.0] and heterogeneous["mixed_8"]["hard_return_0.9"] == 0.116, "Heterogeneous manifest mismatch")
        require([geometric[s]["shortest"] for s in ("fork", "l_room", "chamber_two_trigger")] == [0.81, 0.756, 0.89], "Geometric manifest mismatch")
        require(all(v["history_exact"] == 0 for group in (homogeneous, heterogeneous, geometric) for v in group.values()), "History failure manifest mismatch")
        deltas = [unavoidable[s]["history_exact"] - unavoidable[s]["state_only_exact"] for s in scenarios]
        rng = random.Random(20260925)
        estimates = sorted(statistics.mean(rng.choices(deltas, k=24)) for _ in range(10000))
        ci = [estimates[250], estimates[9749]]
        require(close(statistics.mean(deltas), -0.087) and all(close(a, b) for a, b in zip(ci, [-0.16291666666666665, -0.02466666666666666])) and sum(d < 0 for d in deltas) == 8 and all(d <= 0 for d in deltas), "P0 bootstrap/manifest mismatch")
        def identity(r):
            return r["scenario"], r["seed"], r["planner"]
        earlier = {identity(r): r for r in urows}
        expanded = {identity(r): r for r in trial_rows(primary, "unavoidable_96")}
        common = earlier.keys() & expanded.keys()
        require(len(common) == 24000 and all(earlier[k] == expanded[k] for k in common), "P0/expanded overlap mismatch")
        require(gz.read("source_revision.txt").decode().strip() == "fa565443f3f92417e6116e758f829cb391adbb3c", "Gazebo checkout mismatch")
        require(hashlib.sha256(gz.read("frozen_scenario.yaml")).hexdigest() == "60e43cf2f0015a8f625309be26d440615126bf8f8b88fd597cf45681f5cc1864", "Gazebo scenario digest mismatch")
        trials = json.loads(gz.read("results.json"))["trials"]
        by_key = {(r["planner_id"], r["repetition"]): r for r in trials}
        methods = ("NavFn", "DynNavShortest", "DynNavHistory")
        require(len(trials) == len(by_key) == 24 and set(by_key) == {(p, i) for p in methods for i in range(8)}, "Gazebo trial coverage mismatch")
        require(all(len({by_key[p, i]["latent_draw"] for p in methods}) == 1 for i in range(8)), "Gazebo latent draw pairing mismatch")
        summary = json.loads(gz.read("audit_summary.json"))
        counts = {}
        for p in methods:
            rr = [by_key[p, i] for i in range(8)]
            for r in rr:
                require(r["closure_realized"] == (r["latent_draw"] < r["closure_probability"]) and r["closure_applied"] == (r["trigger_observed"] and r["closure_realized"]) and r["operational_irreversible_failure"] == (not r["navigation_success"] and not r["recovery_feasible"]), "Gazebo event semantics mismatch")
            counts[p] = {"trials": len(rr), **{field: sum(r[field] for r in rr) for field in ("valid_trial", "navigation_success", "trigger_observed", "closure_applied", "recovery_feasible", "operational_irreversible_failure")}}
            fields = {"valid_trials": "valid_trial", "irreversible_failures": "operational_irreversible_failure"}
            require(all(counts[p][fields.get(k, k)] == v for k, v in summary[p].items()), "Gazebo summary mismatch")
        require([counts[p]["recovery_feasible"] for p in methods] == [8, 8, 6] and all(counts[p]["navigation_success"] == counts[p]["valid_trial"] == 8 and counts[p]["operational_irreversible_failure"] == 0 for p in methods), "Gazebo manifest mismatch")
        return {"passed": True, "p0_rows": {"homogeneous": len(hrows), "heterogeneous": len(erows), "geometric": len(grows), "unavoidable": len(urows)}, "p0_total_rows": sum(map(len, (hrows, erows, grows, urows))), "p0_bootstrap_95": ci, "expansion_strata": expansion_strata(earlier, expanded), "p0_expanded_overlap_rows": len(common), "p0_expanded_overlap_scenario_seed_pairs": len({(s, seed) for s, seed, _ in common}), "gazebo_counts": counts}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("p0", type=Path)
    parser.add_argument("gazebo", type=Path)
    parser.add_argument("primary", type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.p0, args.gazebo, args.primary), indent=2, allow_nan=False))
