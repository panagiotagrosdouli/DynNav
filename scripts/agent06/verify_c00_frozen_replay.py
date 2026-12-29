"""Independent success-set enumeration of Agent 01 frozen synthetic cases."""
import csv
import hashlib
import json
import random
from fractions import Fraction
from functools import lru_cache
from pathlib import Path

FAMILIES = {
    'fork': ((0, 1), (0, 2), (1, 3), (2, 3)),
    'bottleneck': ((0, 1), (0, 2), (1, 2), (2, 3)),
    'cycle': ((0, 1), (0, 2), (1, 0), (1, 3), (2, 1), (2, 3)),
}

def oracle(edges, worlds, budget):
    ids = frozenset(range(len(worlds)))
    def weight(success):
        return sum(worlds[i][0] for i in success)

    # Enumerate feasible fixed paths; a blocked edge terminates that path.
    def paths(node, left, possible):
        if node == 3:
            yield possible
            return
        yield frozenset()
        for k, (u, v, cost) in enumerate(edges):
            if u == node and cost <= left:
                yield from paths(v, left-cost, frozenset(i for i in possible if k in worlds[i][1]))

    # Enumerate successful-world subsets attainable by contingent policy trees.
    # Keep all distinct subsets, including stopping or attempting known-blocked edges.
    @lru_cache(None)
    def policies(node, left, possible):
        if node == 3:
            return {possible}
        results = {frozenset()}
        for k, (u, v, cost) in enumerate(edges):
            if u != node or cost > left:
                continue
            opened = frozenset(i for i in possible if k in worlds[i][1])
            blocked = possible - opened
            for a in policies(v, left-cost, opened):
                for b in policies(node, left-cost, blocked):
                    results.add(a | b)
        return results

    denominator = weight(ids)
    fixed = max(map(weight, paths(0, budget, ids)))
    adaptive = max(map(weight, policies(0, budget, ids)))
    clairvoyant = sum(worlds[i][0] for i in ids if max(map(weight, paths(0, budget, frozenset({i})))) > 0)
    return tuple(Fraction(x, denominator) for x in (fixed, adaptive, clairvoyant))


def verify(path):
    with path.open(newline='') as stream:
        rows = list(csv.DictReader(stream))
    expected = {}
    for family_id, (family, links) in enumerate(FAMILIES.items()):
        for seed in range(80):
            rng = random.Random(10000*family_id + seed)
            edges = tuple((u, v, rng.randint(1, 2)) for u, v in links)
            worlds = tuple((rng.randint(1, 4), {i for i in range(len(edges)) if rng.random() < .6}) for _ in range(4))
            for budget in range(1, 6):
                expected[family, seed, budget] = oracle(edges, worlds, budget)
    mismatches = []
    seen = set()
    for row in rows:
        key = row['family'], int(row['seed']), int(row['budget'])
        if key in seen or key not in expected:
            mismatches.append({'key': key, 'reason': 'duplicate or unexpected identity'})
            continue
        seen.add(key)
        for field, value in zip(('fixed', 'adaptive', 'clairvoyant'), expected[key], strict=False):
            if Fraction(row[field]) != value:
                mismatches.append({'key': key, 'field': field, 'actual': row[field], 'expected': str(value)})
    mismatches.extend({'key': k, 'reason': 'missing identity'} for k in sorted(expected.keys()-seen))
    return {'scope': 'Independent exact success-set enumeration on frozen synthetic cases; not physical or external holdout evidence.', 'rows': len(rows), 'expected_cases': len(expected), 'unique_cases': len(seen), 'probability_comparisons': 3*len(seen), 'mismatches': mismatches, 'csv_sha256': hashlib.sha256(path.read_bytes()).hexdigest()}

if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('csv', type=Path)
    args = parser.parse_args()
    result = verify(args.csv)
    print(json.dumps(result, indent=2))
    raise SystemExit(bool(result['mismatches']))
