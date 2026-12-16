"""Independent tiny-instance oracle for Agent 01's finite-world recovery model.

Usage: python verify_recovery.py /path/to/recovery_policy_reference.py
No repository imports or robot operations; the supplied module is loaded locally.
"""

import argparse
import hashlib
import heapq
import importlib.util
import random
import sys
from fractions import Fraction
from itertools import product
from pathlib import Path


def policies(edges, node, safe, budget):
    """Enumerate explicit observation-contingent trees, without belief states."""
    yield None
    if node in safe:
        return
    for i, (source, target, cost) in enumerate(edges):
        if source == node and cost <= budget:
            for yes, no in product(
                policies(edges, target, safe, budget - cost),
                policies(edges, node, safe, budget - cost),
            ):
                yield (i, yes, no)


def simulate(tree, edges, opened, node, safe, budget):
    while node not in safe and tree is not None:
        index, yes, no = tree
        source, target, cost = edges[index]
        assert source == node and cost <= budget
        budget -= cost
        if index in opened:
            node, tree = target, yes
        else:
            tree = no
    return node in safe


def paths(edges, node, safe, budget, prefix=()):
    if node in safe:
        yield prefix
        return
    for i, (source, target, cost) in enumerate(edges):
        if source == node and cost <= budget:
            yield from paths(edges, target, safe, budget - cost, prefix + (i,))


def reachable(edges, opened, start, safe, budget):
    queue = [(0, start)]
    best = {start: 0}
    while queue:
        distance, node = heapq.heappop(queue)
        if node in safe:
            return True
        if distance != best[node]:
            continue
        for i, (source, target, cost) in enumerate(edges):
            candidate = distance + cost
            if (source == node and i in opened and candidate <= budget
                    and candidate < best.get(target, budget + 1)):
                best[target] = candidate
                heapq.heappush(queue, (candidate, target))
    return False


def verify(module):
    rng = random.Random(70701)
    cases = 0
    for trial in range(64):
        # Includes cycles, parallel edges, multiple safe nodes and unequal masses.
        edges = tuple((rng.randrange(4), rng.randrange(4), rng.randint(1, 3))
                      for _ in range(5))
        worlds = tuple((rng.randint(1, 7), frozenset(i for i in range(5)
                       if rng.randrange(2))) for _ in range(3))
        start = rng.randrange(4)
        safe = frozenset(rng.sample(range(4), 1 + trial % 2))
        total = sum(weight for weight, _ in worlds)
        for budget in range(4):
            fixed = max((sum(w for w, opened in worlds if set(path) <= opened)
                         for path in paths(edges, start, safe, budget)), default=0)
            by_action = {}
            for tree in policies(edges, start, safe, budget):
                score = sum(w for w, opened in worlds
                            if simulate(tree, edges, opened, start, safe, budget))
                action = None if tree is None else tree[0]
                by_action[action] = max(score, by_action.get(action, 0))
            adaptive = max(by_action.values())
            upper = sum(w for w, opened in worlds
                        if reachable(edges, opened, start, safe, budget))
            expected = tuple(Fraction(v, total) for v in (fixed, adaptive, upper))
            actual = module.recovery_bounds(range(4), edges, worlds, start, safe, budget)
            observed = (actual.fixed_path, actual.adaptive, actual.clairvoyant)
            assert observed == expected, (trial, budget, observed, expected)
            assert by_action.get(actual.first_action) == adaptive, (trial, budget, actual)
            cases += 1
    # Strict adaptive advantage: failure of either first choice leaves a viable alternative.
    edges = ((0, 1, 1), (0, 2, 1))
    worlds = ((2, {0}), (3, {1}))
    actual = module.recovery_bounds(range(3), edges, worlds, 0, {1, 2}, 2)
    assert (actual.fixed_path, actual.adaptive, actual.clairvoyant) == (Fraction(3, 5), 1, 1)
    print(f"PASS: {cases} tiny-instance differential cases + 1 strict-gap known answer")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    args = parser.parse_args()
    payload = args.source.read_bytes()
    blob = hashlib.sha1(f"blob {len(payload)}\0".encode() + payload).hexdigest()
    print(f"source Git blob: {blob}", flush=True)
    spec = importlib.util.spec_from_file_location("candidate_recovery", args.source)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    verify(module)


if __name__ == "__main__":
    main()
