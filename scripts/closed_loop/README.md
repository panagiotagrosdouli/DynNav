# Drive a robot with its own algorithm

Nineteen robots whose ROS 2 missions only watch their sensors drive here in Gazebo, and the contribution's own code decides what they do. [Results](../../results/closed_loop/RESULTS.md)

## Run it

You need Gazebo Harmonic with its Python packages (`gz.sim8`, `gz.transport13`), NumPy, SciPy, PyYAML and pydantic. C12 and C24 also need PyTorch. ROS is not needed.

```bash
python scripts/closed_loop/run.py --ids C18 --seeds 1 --show    # one scene, with and without the contribution
python scripts/closed_loop/run.py --out my_trials.jsonl         # the full protocol: 19 robots, 20 scenes, two drives each
python scripts/closed_loop/report.py                            # rebuild the table and the robot pages
```

The first C12 run trains its predictor once (about ten minutes on a processor) and keeps it in `.cache/`.

## How it works

| File | What it does |
|---|---|
| [`sim.py`](sim.py) | A small arena with the fleet's own robot models. Gazebo advances only when asked, so a busy computer does not change the timing. Repeated drives still differ a little |
| [`missions.py`](missions.py) | One function for each robot. Its text names the job, the plain alternative and what is simulated in software |
| [`run.py`](run.py) | Runs the trials, each in its own process, and keeps every one |
| [`protocol.yaml`](protocol.yaml) | Scenes, test and rules, committed before the final drives |

These drives use Gazebo directly. The [ROS 2 missions](../dedicated_robot/README.md) use the same robots with SLAM and Nav2.

---

## Navigation

- [DynNav project root](../../README.md)
- [Parent directory guide](../README.md)
