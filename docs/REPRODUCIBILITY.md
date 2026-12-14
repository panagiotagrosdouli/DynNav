# Reproducibility

## Environment

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .[dev]
```

Alternatively:

```bash
docker build -t dynnav .
docker run --rm dynnav
```

## Benchmarks

```bash
dynnav-benchmark \
  --config configs/benchmark.yaml \
  --out-csv results/benchmarks/dynnav_benchmark.csv \
  --summary results/benchmarks/summary.md
```

## Figures

```bash
python scripts/generate_research_assets.py
python scripts/make_demo_gif.py
```

## Determinism

Synthetic scenarios are generated from explicit seeds. Reported benchmark tables must include the configuration file and seed range used to generate the result.

## Known reproducibility gaps

ROS 2, Gazebo, and hardware experiments require platform-specific dependencies and are not part of the default CI job. Those experiments should include environment manifests and raw logs before being described as validated.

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
