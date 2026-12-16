"""Exploratory disjoint decomposition of retained synthetic P0/primary trials."""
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

PLANNERS = {'shortest', 'state_only_exact', 'state_only_single', 'history_exact'}
DIGESTS = ('e065873facb23770ad7f0d667a9b70638fa67f95f2163e5695af741c6d0d7175',
           '0c9c9cf46f4fd81034f6e91381cd298b1ff0071d5658c50cada4a22afc624958')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def group_rows(rows, n_scenarios, n_seeds):
    groups = collections.defaultdict(dict)
    for r in rows:
        key = r['scenario'], int(r['seed'])
        p = r['planner']
        require(p in PLANNERS and p not in groups[key], 'unknown/duplicate planner')
        require(r['return_infeasible'] in ('True', 'False'), 'invalid binary outcome')
        require(int(r['path_length']) >= 0, 'negative path length')
        groups[key][p] = r
    require(set(groups) == {(f'frozen_{i:02d}', j) for i in range(n_scenarios)
                            for j in range(n_seeds)}, 'missing/unexpected case')
    require(all(set(v) == PLANNERS for v in groups.values()), 'missing planner')
    return dict(groups)


def read_archive(path, digest, member, n_scenarios, n_seeds):
    require(hashlib.sha256(path.read_bytes()).hexdigest() == digest, 'archive digest mismatch')
    with zipfile.ZipFile(path) as z:
        require(z.testzip() is None, 'ZIP CRC mismatch')
        with io.TextIOWrapper(z.open(member), encoding='utf-8') as f:
            return group_rows(csv.DictReader(f), n_scenarios, n_seeds)


def partition(a, b):
    common = set(a) & set(b)
    require(all(a[k] == b[k] for k in common), 'conflicting shared rows')
    return common, set(a)-common, set(b)-common


def summarize(data, keys, reps=10000, seed=20261216):
    require(bool(keys), 'empty stratum')
    counts = dict(both_infeasible=0, neither_infeasible=0,
                  baseline_only_infeasible=0, history_only_infeasible=0)
    groups = collections.defaultdict(list)
    for key in sorted(keys):
        a, b = (data[key][p] for p in ('state_only_exact', 'history_exact'))
        x, y = (r['return_infeasible'] == 'True' for r in (a, b))
        label = ('both_infeasible' if x and y else 'neither_infeasible' if not x and not y
                 else 'baseline_only_infeasible' if x else 'history_only_infeasible')
        counts[label] += 1
        groups[key[0]].append((int(y)-int(x), int(b['path_length'])-int(a['path_length'])))
    deltas = [statistics.mean(v[0] for v in g) for g in groups.values()]
    lengths = [statistics.mean(v[1] for v in g) for g in groups.values()]
    rng = random.Random(seed)
    boot = sorted(statistics.mean(rng.choices(deltas, k=len(deltas))) for _ in range(reps))
    return {'scenarios': len(groups), 'pairs': len(keys), **counts,
            'baseline_rate': (counts['both_infeasible']+counts['baseline_only_infeasible'])/len(keys),
            'history_rate': (counts['both_infeasible']+counts['history_only_infeasible'])/len(keys),
            'paired_micro_risk_difference': (counts['history_only_infeasible']-counts['baseline_only_infeasible'])/len(keys),
            'scenario_macro_risk_difference': statistics.mean(deltas),
            'scenario_bootstrap_95': [boot[math.floor(.025*reps)], boot[math.ceil(.975*reps)-1]],
            'scenario_macro_path_length_difference': statistics.mean(lengths),
            'scenario_improved': sum(d < 0 for d in deltas),
            'scenario_tied': sum(d == 0 for d in deltas),
            'scenario_worsened': sum(d > 0 for d in deltas)}


def audit(p0, primary):
    a = read_archive(p0, DIGESTS[0], 'unavoidable_history/trials.csv', 24, 500)
    b = read_archive(primary, DIGESTS[1], 'unavoidable_96/trials.csv', 96, 250)
    shared, old_only, expanded_only = partition(a, b)
    require(len(shared) == 6000 and len(old_only) == 6000 and len(expanded_only) == 18000,
            'unexpected partition size')
    require(not ({k[0] for k in a} & {k[0] for k in expanded_only}), 'expanded-only scenario reused')
    union = a | b
    return {'scope': 'Exploratory synthetic retained-output reanalysis; not new independent external validation.',
            'bootstrap': {'unit': 'scenario', 'reps': 10000, 'seed': 20261216, 'intervals': 'marginal percentile'},
            'input_sha256': list(DIGESTS), 'shared_planner_rows': len(shared)*len(PLANNERS),
            'unique_scenario_seed_pairs_union': len(union), 'unique_scenarios_union': len({k[0] for k in union}),
            'strata': {'shared': summarize(a, shared), 'p0_only_old_scenarios': summarize(a, old_only),
                       'primary_only_novel_scenarios': summarize(b, expanded_only),
                       'p0_full': summarize(a, set(a)), 'primary_full': summarize(b, set(b)),
                       'deduplicated_union': summarize(union, set(union))},
            'physical_trials': 0}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('p0', type=Path)
    parser.add_argument('primary', type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.p0, args.primary), indent=2, allow_nan=False))
