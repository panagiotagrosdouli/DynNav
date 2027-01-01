# Reproducibility

## Environment

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev,dashboard,researcher]"
```

Alternatively:

```bash
docker build -t dynnav .
docker run --rm dynnav
```

## Commands

| What | Command |
|---|---|
| Smoke check, seconds | `python -m dynnav.demo` and `python -m dynnav.experiments.planner_comparison --smoke` |
| Unit tests | `python -m pytest -q` |
| Planner benchmark | `python -m dynnav.benchmarks` |
| Full planner comparison | `python -m dynnav.experiments.planner_comparison --out results/my_comparison` |
| The 26 contributions | `python scripts/run_contribution_suite.py` |
| Paper on hazard history, numbers and figures | `bash scripts/reproduce_interaction_paper.sh` |
| Check the registry and the catalogue | `python scripts/validate_contribution_registry.py` and `python scripts/contribution_catalogue.py --check` |

Each study keeps its protocol, its trials and its own commands next to its results.

The benchmark and the comparison write a `provenance` file with the command, seed, settings, package versions and git commit. They refuse to replace a result that git tracks unless you add `--overwrite`.

## Figures

```bash
python scripts/generate_research_assets.py
python scripts/make_demo_gif.py
```

## Determinism

Synthetic scenarios are generated from explicit seeds. Reported benchmark tables must include the configuration file and seed range used to generate the result.

## Known reproducibility gaps

- Times depend on the computer. Routes and probabilities do not.
- Gazebo runs are not bit-identical. The studies therefore repeat each drive and report intervals.
- The default CI needs no ROS 2. Gazebo runs in its own workflows; see the [ROS 2 guide](ROS2_GUIDE.md).

## December 14 offline pilots

Run in a clean checkout with Python 3.12.16 on CPU. Keep the two downloads outside Git. The scripts reject unexpected hashes. Use a disposable checkout for regeneration because reports include elapsed times.

```bash
python -m pip install numpy==2.3.5 scipy==1.17.0 scikit-learn==1.8.0 Pillow==13.0.0 matplotlib pytest
cd experiments/recorded_pilots
work=$(mktemp -d)
curl -fLsS https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/data/map_office.zip -o "$work/map.zip"
curl -fLsS https://archive.ics.uci.edu/static/public/138/robot+execution+failures.zip -o "$work/uci.zip"
export OPENBLAS_NUM_THREADS=1
python atlas.py "$work/map.zip"
python clarity.py "$work/uci.zip"
python plot.py
python -m pytest -q test_pilots.py
```

Seeds 11, 22 and 33. Atlas reduces 5×5 free blocks to 0.25 m cells on the largest component. The points array stores four landmarks, 28 training goals, four validation goals and twelve test pairs in order. Training uses 256 sampled starts per goal and exact BFS excess over Manhattan divided by 100. Inputs are row, column, goal row, goal column and Manhattan distance divided by 200. One 16-unit ReLU layer uses Adam with a 120 epoch cap. The checkpoint stores hidden weights by neuron, hidden biases, output weights and bias. The first attempted fit used a positional layer argument incompatible with sklearn 1.8 and failed before training. The keyword form fixed this.

Clarity uses the first of three shuffled stratified group folds per task and seed. The original uniqueness check stopped on repeated feature vectors before evaluation. Grouping by exact features replaced that assumption. Columns are six means, six population standard deviations and six ranges in source order. Scaling and balanced logistic regression use training rows only. JSON contains test indices, scaler, coefficients, classes, iteration counts and prediction contrasts. The solver supplies no per-iteration loss trace.

With project dependencies installed, the broader local command was `PYTHONPATH=src python -m pytest -q tests experiments/recorded_pilots`. After repairs 920 passed and 34 were skipped. Two dependency warnings remained.
