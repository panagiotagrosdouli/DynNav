"""Turn the kept trials into results/closed_loop/RESULTS.md and the block on each robot's page.

python scripts/closed_loop/report.py            # write
python scripts/closed_loop/report.py --check    # fail if a file is out of date
"""

from __future__ import annotations

import argparse
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TRIALS = ROOT / "results/closed_loop/trials.jsonl"
START, END = "<!-- closed-loop:start -->", "<!-- closed-loop:end -->"

# id: (what the contribution decides, the plain alternative, the job)
MISSIONS = {
    "C05": ("Speed, from the risk that the lidar sees", "Full speed", "Pass a crossing person without touching"),
    "C06": ("Route with charging stops", "Shortest route", "Reach the goal before the battery is empty"),
    "C08": ("When to stop trusting the wheels", "Trusts the wheels", "Drive a corridor while odometry is attacked"),
    "C09": ("Who goes first", "Everybody takes the shortest route", "Four robots cross one room without touching"),
    "C10": ("Speed near people", "Full speed", "Pass two people slowly enough"),
    "C11": ("Whether to accept a proposed goal", "Accepts any confident answer", "Go to the requested place"),
    "C12": ("When to cross, from predicted carts", "Crosses when the lane is clear now", "Cross between two carts"),
    "C13": ("Commands, from a learned motion model", "Nominal motion model", "Drive blind to a point on worn wheels"),
    "C14": (
        "Which faulty part to correct",
        "The part with the largest change",
        "Drive a corridor with one faulty part",
    ),
    "C15": ("When to back away, from events", "Compares 3 Hz camera frames", "Get out of a rolling ball's way"),
    "C16": ("Steering, learned by three robots", "Steering learned by one robot", "Reach goals on all sides"),
    "C17": ("Route through rooms and doors", "Takes the door towards the goal", "Reach a room without a detour"),
    "C18": ("Correction of every speed command", "Uncorrected commands", "Pass pillars without touching"),
    "C19": ("Stops, read from a written order", "Place names in list order", "Visit the ordered places in order"),
    "C20": ("Recovery, from the failure report", "Always drives around", "Recover from one of three failures"),
    "C23": ("Route on a Gaussian map", "Route on raw depth points", "Reach a goal behind boxes"),
    "C24": ("Where to look next", "The nearest new places", "Learn the depth of a scene"),
    "C25": ("When to distrust the lidar", "Believes every scan", "Stop before a box that an attacker hides"),
    "C26": ("Which proposed route to drive", "The cheapest offer", "Reach the goal although one robot lies"),
}
ROS = {
    "C01": "its learned A* plans the route as a Nav2 plugin, and the robot drives it",
    "C02": "Nav2 drives the robot, and C02 checks its error intervals against the true position",
    "C03": "the robot drives a route that C03 planned on the live map",
    "C04": "the robot drives a route that C04 planned on the live map",
    "C05": "the robot stands still while C05 watches the live lidar, also when the scans stop",
    "C06": "the robot stands still while C06 follows a battery model",
    "C07": "the robot drives to a view that C07 chose on the live map",
    "C08": "the robot stands still while C08 checks live scans",
    "C09": "two robots stand still while C09 forecasts their distance",
    "C10": "the robot stands still while C10 judges the distance to a person-sized pillar",
    "C21": "the robot learns to drive to a point with PPO, on the spot",
    "C22": "the robot learns to drive with PPO, with and without a curriculum",
}
SECOND = {
    "C12": "137 of 200 new scenes, the plain alternative 110. A line through each cart's last positions reaches 162.",
    "C23": "145 of 150 new scenes, the plain alternative 134. Counting points per cell gives 146. No benefit shown.",
}
# A stronger simple method, and how many of 50 new scenes it and the contribution finished.
STRONG = {
    "C05": ("stop while anything in front is nearer than 1 m", 50, 47),
    "C06": ("nearest useful station when the battery will not last", 50, 50),
    "C08": ("average difference of wheels and gyro over one second", 50, 50),
    "C09": ("one robot crosses at a time", 50, 50),
    "C10": ("a quarter of full speed within 1.6 m", 50, 50),
    "C11": ("the same answer must come twice", 48, 50),
    "C13": ("one correction factor for each wheel", 46, 50),
    "C14": ("blame a slow wheel, otherwise the gyro", 50, 50),
    "C18": ("obstacles push the robot away", 47, 47),
    "C19": ("places in the order of the text", 25, 50),
    "C25": ("alarm when a scan loses 3% of its returns", 50, 50),
    "C26": ("the offer with the middle cost", 50, 50),
}
PASSIVE = "the robot stands still while {} works on its live sensor data"


def mcnemar(only_with: int, only_plain: int) -> float:
    total, low = only_with + only_plain, min(only_with, only_plain)
    return min(1.0, 2 * sum(math.comb(total, k) for k in range(low + 1)) / 2**total)


def holm(values: dict[str, float]) -> dict[str, float]:
    adjusted, worst = {}, 0.0
    for rank, name in enumerate(sorted(values, key=values.get)):
        worst = max(worst, min(1.0, (len(values) - rank) * values[name]))
        adjusted[name] = worst
    return adjusted


def analyse(rows: list[dict]) -> dict[str, dict]:
    result = {}
    for name in MISSIONS:
        done = {(r["seed"], r["with"]): bool(r["done"]) for r in rows if r["id"] == name}
        seeds = sorted({seed for seed, _ in done})
        pairs = [(done[s, True], done[s, False]) for s in seeds]
        result[name] = {
            "trials": len(pairs),
            "with": sum(a for a, _ in pairs),
            "plain": sum(b for _, b in pairs),
            "broken": sum("error" in r for r in rows if r["id"] == name),
            "p": mcnemar(sum(a and not b for a, b in pairs), sum(b and not a for a, b in pairs)),
        }
    for name, value in holm({k: v["p"] for k, v in result.items()}).items():
        row = result[name]
        row["p_holm"] = value
        better = "helps" if row["with"] > row["plain"] else "hurts"
        row["verdict"] = better if value < 0.05 else "not shown"
    return result


def chance(p: float) -> str:
    return "< 0.001" if p < 0.001 else f"{p:.3f}"


def results(table: dict[str, dict]) -> str:
    helps = sum(r["verdict"] == "helps" for r in table.values())
    count = sum(2 * r["trials"] for r in table.values())
    lines = [
        "# Robots that drive with their own algorithm",
        "",
        f"{len(table)} robots, {count} drives in Gazebo. In each scene the robot drives once with its contribution and "
        "once with a plain alternative. "
        "[Protocol](../../scripts/closed_loop/protocol.yaml), committed before the first of these drives.",
        "",
        f"**The contribution helps in {helps} of {len(table)} robots.** For the others no difference was shown. "
        "**The plain alternative ignores the problem.** Against a simple method that looks at it, only C19 finished "
        "more often: [third series](../closed_loop_strong/README.md).",
        "",
        "| Robot | Its algorithm decides | Plain alternative | Job | Done with | Done plain | p (Holm) | Result |",
        "|---|---|---|---|---:|---:|---:|---|",
    ]
    for name, r in table.items():
        decides, plain, job = MISSIONS[name]
        counts = f"{r['with']}/{r['trials']} | {r['plain']}/{r['trials']}"
        lines.append(f"| {name} | {decides} | {plain} | {job} | {counts} | {chance(r['p_holm'])} | {r['verdict']} |")
    lines += [
        "",
        "Read this with care:",
        "",
        "- **The scenes contain the problem** that the contribution is meant for, so the plain robot often fails by "
        "design. The table does not say how often such a problem occurs.",
        "- **Simulation only.** Most of these robots know their position from the simulator; the "
        "[protocol](../../scripts/closed_loop/protocol.yaml) lists which. "
        "[Each mission's text](../../scripts/closed_loop/missions.py) says what is simulated in software, such as the "
        "battery in C06 and the stand-in for a vision-language model in C11.",
        "- The contact check was made finer after these drives. The 98 drives where it could matter were repeated, and "
        "no outcome changed.",
        "- **Repeated on 2 January 2027.** The code of eleven robots had been corrected, so their 440 drives ran again: "
        "[repeat_2027-01-02.jsonl](repeat_2027-01-02.jsonl). Ten robots finished exactly the same scenes. C23 reached "
        "18/20 instead of 16/20, which still shows no benefit over 20/20. Some of its plain drives moved a little too, "
        "so the correction is not the only possible reason. The table keeps the registered drives.",
        "- **C12 and C23 were repaired and driven again**, 1,500 drives with a stronger simple method next to them: "
        "[second series](../closed_loop_second/README.md). C12 then helps, but less than the simple method. "
        "C23 still shows no benefit.",
        "- C01–C04, C07, C21 and C22 are not listed because they already drive in their "
        "[ROS 2 missions](../mission_repeats/RESULTS.md).",
        "",
        "All drives: [trials.jsonl](trials.jsonl). To repeat them: [guide](../../scripts/closed_loop/README.md).",
        "",
    ]
    return "\n".join(lines)


def block(name: str, table: dict[str, dict]) -> str:
    lines = [START, "", "## What its algorithm does in Gazebo", ""]
    lines.append(
        f"- **ROS 2 mission:** {ROS.get(name, PASSIVE.format(name))}. "
        "Finished in [10 of 10 repetitions](../../../results/mission_repeats/RESULTS.md)."
    )
    if name in table:
        decides, plain, job = MISSIONS[name]
        r = table[name]
        lines += [
            f"- **Drive of its own:** the robot must {job[0].lower() + job[1:]}. {name} decides: "
            f"{decides[0].lower() + decides[1:]}. "
            f"Done in {r['with']} of {r['trials']} scenes; the plain alternative "
            f"({plain[0].lower() + plain[1:]}) in {r['plain']}. "
            f"[All robots](../../../results/closed_loop/RESULTS.md) · [run it](../../../scripts/closed_loop/README.md)",
        ]
        if r["verdict"] == "not shown":
            lines.append("- No difference between the two was shown.")
        if name in STRONG:
            method, simple, own = STRONG[name]
            lines.append(
                f"- **Against a stronger simple method** ({method}): {own} of 50 new scenes, the simple method {simple}. "
                + ("The contribution is better." if name == "C19" else "No advantage in finishing the job was shown.")
                + " [Third series](../../../results/closed_loop_strong/README.md)"
            )
        if name in SECOND:
            lines.append(f"- **After a repair:** {SECOND[name]} [Second series](../../../results/closed_loop_second/README.md)")
    lines += ["", "Simulation only; no physical robot.", "", END]
    return "\n".join(lines)


def pages(table: dict[str, dict]) -> dict[Path, str]:
    fleet = json.loads((ROOT / "configs/contributions/robot_fleet.json").read_text())["robots"]
    written = {}
    for robot in fleet:
        path = ROOT / robot["directory"] / "robot/README.md"
        text = path.read_text()
        new = block(robot["id"], table)
        if START in text:
            text = re.sub(re.escape(START) + ".*?" + re.escape(END), lambda _, new=new: new, text, flags=re.S)
        else:  # before the first section
            head, mark, rest = text.partition("\n## ")
            text = f"{head.rstrip()}\n\n{new}\n{mark}{rest}"
        written[path] = text
    return written


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    table = analyse([json.loads(line) for line in TRIALS.read_text().splitlines()])
    files = {TRIALS.with_name("RESULTS.md"): results(table), **pages(table)}
    old = [str(p.relative_to(ROOT)) for p, text in files.items() if not p.exists() or p.read_text() != text]
    if args.check:
        raise SystemExit(f"out of date, run scripts/closed_loop/report.py: {old}" if old else 0)
    for path, text in files.items():
        path.write_text(text)
    for name, row in table.items():
        print(name, f"with {row['with']}/{row['trials']}", f"plain {row['plain']}/{row['trials']}", row["verdict"])


if __name__ == "__main__":
    main()
