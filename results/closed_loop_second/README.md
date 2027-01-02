# Do C12 and C23 help after their repair?

The [first series](../closed_loop/RESULTS.md) showed no benefit for either. Both had faults, which are now repaired:

- **C12** looked ahead at two fixed times, while the robot stays in the lane for longer. It now asks where the robot will be after 1.5, 3, 4.5 and 6 s.
- **C23** placed obstacles at negative coordinates one cell off, and took single wrong depth readings for obstacles.

Each scene was driven with the plain method of the first series, with a simple textbook method, and with the contribution. [Table and tests](RESULTS.md)

## Answer

- **C12 helps, but a simpler method helps more.** It crosses in 137 of 200 scenes, against 110 for going when the lane is clear. Drawing a line through the last three positions of each cart reaches 162, and needs no training. For two carts at steady speed, use the line.
- **C23 shows no benefit.** With 3% wrong readings it reaches the goal in 145 of 150 scenes, against 134 for raw points (p = 0.053 after correction). Counting at least two points per cell gives 146. With 30% wrong readings the three are 133, 128 and 137.

## Read this with care

- Simulation only, and the robot knows its own position from the simulator.
- The carts move at steady speed and turn at the ends, which suits the line. Whether the learned model is better with less regular motion was not tested.
- These numbers replace nothing: the first series stays as it was, with its own code and scenes.

## Repeat it

```bash
python scripts/closed_loop/second.py --ids C12 --seeds 1-3 --show        # a few scenes
python scripts/closed_loop/second.py --out my_trials.jsonl               # all 1,500 drives, 75 minutes on two cores
python scripts/closed_loop/report_second.py                              # rebuild the table
```

It needs the same programs as the [first series](../../scripts/closed_loop/README.md#run-it).
