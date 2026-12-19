"""Generate a proposed paired experiment schedule, not mission results."""
import argparse
import json
import random


def schedule(scenario, policies, pairs=30, master_seed=635):
    if not scenario.strip() or len(policies) != 2 or len(set(policies)) != 2:
        raise ValueError("Provide one scenario and two distinct policies")
    if any(not p.strip() for p in policies) or not 1 <= pairs <= 100000:
        raise ValueError("Invalid policies or pair count")
    rng = random.Random(master_seed)
    seeds = rng.sample(range(2**31), pairs)
    rows = []
    for i, seed in enumerate(seeds):
        order = policies if i % 2 == 0 else policies[::-1]
        for position, policy in enumerate(order, 1):
            rows.append(dict(scenario=scenario, pair_id=f"{scenario}-{i+1:04d}",
                             policy=policy, seed=seed, order=position))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenario", required=True, choices=["C01", "C03", "C04", "C07"])
    parser.add_argument("--policies", nargs=2, required=True,
                        help="Explicit applicable comparator and experimental policy")
    parser.add_argument("--pairs", type=int, default=30)
    parser.add_argument("--master-seed", type=int, default=635)
    args = parser.parse_args()
    try:
        rows = schedule(args.scenario, args.policies, args.pairs, args.master_seed)
    except ValueError as exc:
        parser.error(str(exc))
    for row in rows:
        print(json.dumps(row, sort_keys=True))


if __name__ == "__main__":
    main()
