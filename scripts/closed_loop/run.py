"""Drive the closed-loop missions, with and without each contribution, and keep every trial.

    python scripts/closed_loop/run.py --ids C18 --seeds 1 --show
    python scripts/closed_loop/run.py --out results/closed_loop/trials.jsonl      # the full protocol

Every trial is its own process with its own simulator. Finished trials are kept,
so an interrupted run can go on. A trial that breaks counts as not done.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

HERE = Path(__file__).resolve().parent


def plain(value):
    return round(float(value), 4) if hasattr(value, "__float__") else str(value)


def one(mission: str, seed: int, use: bool) -> None:
    import os

    from missions import MISSIONS

    result = MISSIONS[mission](seed, use)
    print("RESULT " + json.dumps(result, default=plain), flush=True)
    os._exit(0)  # the renderer of a finished simulator may hang on a normal exit


def trial(mission: str, seed: int, use: bool, limit: float) -> dict:
    row = {"id": mission, "seed": seed, "with": use}
    command = [sys.executable, str(HERE / "run.py"), "--one", mission, str(seed), str(int(use))]
    try:
        run = subprocess.run(command, capture_output=True, text=True, timeout=limit, cwd=HERE)
        lines = [line for line in run.stdout.splitlines() if line.startswith("RESULT ")]
        if lines:
            result = json.loads(lines[-1][7:])
            return {**row, **{k: round(v, 4) if isinstance(v, float) else v for k, v in result.items()}}
        error = (run.stderr.strip().splitlines() or ["no output"])[-1]
    except subprocess.TimeoutExpired:
        error = f"no result within {limit:.0f} s"
    return {**row, "done": False, "error": error[:300]}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--one", nargs=3, help=argparse.SUPPRESS)
    parser.add_argument("--ids", default="")
    parser.add_argument("--seeds", default="", help="for example 1,2 or 100-119; default: the protocol's seeds")
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--limit", type=float, default=900, help="seconds for one trial")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--show", action="store_true", help="print every trial")
    args = parser.parse_args()
    if args.one:
        return one(args.one[0], int(args.one[1]), args.one[2] == "1")
    import yaml

    protocol = yaml.safe_load((HERE / "protocol.yaml").read_text())
    ids = [i.strip().upper() for i in args.ids.split(",") if i.strip()] or list(protocol["missions"])
    text = args.seeds or protocol["seeds"]
    low, _, high = str(text).partition("-")
    seeds = [int(s) for s in text.split(",")] if "," in text else list(range(int(low), int(high or low) + 1))
    kept = [json.loads(line) for line in args.out.read_text().splitlines()] if args.out and args.out.exists() else []
    done = {(r["id"], r["seed"], r["with"]) for r in kept}
    jobs = [(i, s, use) for i in ids for s in seeds for use in (True, False) if (i, s, use) not in done]
    if any(job[0] == "C12" for job in jobs):  # train the predictor once, before the trials need it
        subprocess.run([sys.executable, "-c", "import missions; missions.c12_model()"], check=True, cwd=HERE)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(args.jobs) as pool:
        for future in as_completed([pool.submit(trial, *job, args.limit) for job in jobs]):
            row = future.result()
            kept.append(row)
            if args.show:
                print(json.dumps(row), flush=True)
            if args.out:
                with args.out.open("a") as stream:
                    stream.write(json.dumps(row) + "\n")
    for i in ids:
        mine = [r for r in kept if r["id"] == i and r["seed"] in seeds]
        counts = [
            f"{sum(r['done'] for r in mine if r['with'] is use)}/{sum(r['with'] is use for r in mine)}"
            for use in (True, False)
        ]
        print(f"{i}: with {counts[0]}, plain {counts[1]}")


if __name__ == "__main__":
    main()
