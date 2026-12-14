"""C02: offline MR.CLAM replay using DynNav's existing PyTorch drift network.

No synthetic inputs, no redistribution. Only commanded velocities are features.
Initial ground truth is an oracle used to define the target, not a live SLAM input.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import urllib.request

import numpy as np
import torch

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
MANIFEST = HERE.parent / "results" / "mrclam_three_way_uncertainty.json"


def model_class():
    spec = importlib.util.spec_from_file_location(
        "dynnav_drift", REPO / "neural_uncertainty" / "online_drift_uncertainty.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.SimpleDriftUncertaintyNet


def load_source(root, source, manifest, download):
    file = root / source["path"]
    if not file.exists() and download:
        file.parent.mkdir(parents=True, exist_ok=True)
        url = ("https://raw.githubusercontent.com/" + manifest["source_repo"]
               + "/" + manifest["source_commit"] + "/" + source["path"])
        with urllib.request.urlopen(url, timeout=90) as response:
            data = response.read()
        # Do not publish or cache unexpected data.
        verify(data, source)
        file.write_bytes(data)
    data = file.read_bytes()
    verify(data, source)
    return np.loadtxt(file, ndmin=2)


def verify(data, source):
    blob = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
    if len(data) != source["ascii_bytes"] or blob != source["git_blob"]:
        raise ValueError("Source identity mismatch: " + source["path"])


def windows(g, o, h):
    for a, n in ((g, 4), (o, 3)):
        if a.shape[1] != n or len(a) < 2 or not np.isfinite(a).all() or np.any(np.diff(a[:, 0]) < 0):
            raise ValueError("Invalid MR.CLAM recording")
    t = np.arange(np.ceil(max(g[0, 0], o[0, 0])),
                  np.floor(min(g[-1, 0], o[-1, 0])) - h + 1, h)

    def nearest(times):
        right = np.searchsorted(g[:, 0], times, side="left").clip(1, len(g) - 1)
        left = right - 1
        return g[np.where(abs(g[right, 0] - times) <= abs(g[left, 0] - times), right, left)]

    a, b = nearest(t), nearest(t + h)
    ix = np.searchsorted(o[:, 0], a[:, 0], side="right") - 1
    u = o[ix.clip(0)]
    good = ((ix >= 0) & (abs(a[:, 0] - t) <= .05)
            & (abs(b[:, 0] - t - h) <= .05)
            & (a[:, 0] - u[:, 0] <= .1) & (b[:, 0] > a[:, 0]))
    a, b, u = a[good], b[good], u[good]
    dt, v, w, theta = b[:, 0] - a[:, 0], u[:, 1], u[:, 2], a[:, 3]
    # Stable constant-twist integration, including zero angular velocity.
    distance = v * dt * np.sinc(w * dt / (2 * np.pi))
    dx = distance * np.cos(theta + w * dt / 2)
    dy = distance * np.sin(theta + w * dt / 2)
    return np.column_stack((abs(v), abs(w), np.hypot(b[:, 1]-a[:, 1]-dx, b[:, 2]-a[:, 2]-dy)))


def quantile(scores, level):
    k = int(np.ceil((len(scores) + 1) * level))
    if not 1 <= k <= len(scores):
        raise ValueError("Insufficient calibration rows")
    return float(np.sort(scores)[k - 1])


def experiment(groups, h, test_id, out):
    cal_id = (test_id + 1) % 5
    train_ids = [i for i in range(5) if i not in (test_id, cal_id)]
    train = np.concatenate([groups[i] for i in train_ids])
    cal, test = groups[cal_id], groups[test_id]
    if min(len(train), len(cal), len(test)) == 0:
        raise ValueError("Empty split")
    seed = 2026 + 10*h + test_id
    torch.manual_seed(seed)
    center = train[:, :2].mean(0)
    scale = np.maximum(train[:, :2].std(0), 1e-8)
    y_scale = max(float(train[:, 2].std()), 1e-8)

    def inputs(rows):
        return torch.tensor((rows[:, :2]-center)/scale, dtype=torch.float32)

    model = model_class()(input_dim=2)
    opt = torch.optim.Adam(model.parameters(), lr=1e-3)
    x = inputs(train)
    y = torch.tensor(train[:, 2:3]/y_scale, dtype=torch.float32)
    model.train()
    for _ in range(100):
        for batch in torch.randperm(len(train)).split(128):
            opt.zero_grad()
            loss = torch.nn.functional.mse_loss(model(x[batch]), y[batch])
            if not torch.isfinite(loss):
                raise ValueError("Nonfinite loss")
            loss.backward()
            opt.step()

    def predict(rows, offset):
        torch.manual_seed(seed + offset)
        model.train()  # MC dropout, no optimization on calibration or test.
        with torch.no_grad():
            pred = torch.stack([model(inputs(rows)).flatten() for _ in range(32)])
        model.eval()
        mu = np.maximum(0, pred.mean(0).numpy()*y_scale)
        sd = np.maximum(pred.std(0, unbiased=False).numpy()*y_scale, .001)
        if not (np.isfinite(mu).all() and np.isfinite(sd).all()):
            raise ValueError("Nonfinite predictions")
        return mu, sd

    cm, cs = predict(cal, 1000)
    tm, ts = predict(test, 2000)
    records = {}
    for level in (.90, .95, .99):
        fixed = quantile(cal[:, 2], level)
        q = quantile((cal[:, 2]-cm)/cs, level)
        additive = quantile(cal[:, 2]-cm, level)
        bounds = {"fixed": np.full(len(test), fixed),
                  "mc_dropout_calibrated": np.maximum(0, tm + q*ts),
                  "additive_calibrated": np.maximum(0, tm + additive)}
        records[str(level)] = {
            name: {"covered": int(np.count_nonzero(test[:, 2] <= bound)),
                   "coverage": float(np.mean(test[:, 2] <= bound)),
                   "mean_radius_m": float(bound.mean())}
            for name, bound in bounds.items()
        }
        records[str(level)]["calibration"] = {"fixed_m": fixed, "normalized_q": q, "additive_m": additive}
    checkpoint = out / f"h{h}_robot{test_id+1}.pt"
    torch.save(model.state_dict(), checkpoint)
    return {"horizon_s": h, "test_robot": test_id+1, "cal_robot": cal_id+1,
            "train_robots": [i+1 for i in train_ids], "seed": seed,
            "n_train": len(train), "n_cal": len(cal), "n_test": len(test),
            "normalization": {"center": center.tolist(), "scale": scale.tolist(), "target_scale": y_scale},
            "parameter_count": sum(p.numel() for p in model.parameters()),
            "test_mae_m": float(np.abs(tm-test[:, 2]).mean()), "levels": records,
            "checkpoint": checkpoint.name, "checkpoint_sha256": hashlib.sha256(checkpoint.read_bytes()).hexdigest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--download", action="store_true", help="Fetch pinned mirror files if absent")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    manifest = json.loads(MANIFEST.read_text())
    groups = {1: [], 3: []}
    for robot in range(5):
        ground, odom = [load_source(args.data_root, s, manifest, args.download)
                        for s in manifest["source_files"][2*robot:2*robot+2]]
        for h in groups:
            groups[h].append(windows(ground, odom, h))
    expected = {int(r["horizon_s"]): r["robot_windows"] for r in manifest["results"]}
    for h, rows in groups.items():
        if [len(r) for r in rows] != expected[h]:
            raise ValueError(f"Window count differs from earlier replay at {h}s")
    folds = [experiment(rows, h, i, args.out) for h, rows in groups.items() for i in range(5)]
    report = {"source_commit": manifest["source_commit"], "source_files": manifest["source_files"],
              "torch": torch.__version__, "numpy": np.__version__, "folds": folds,
              "limitations": "Single session, oracle initial pose, command velocities, scalar error; no sensor covariance, online navigation, or exchangeability guarantee. Not the original five-feature model."}
    (args.out / "report.json").write_text(json.dumps(report, indent=2, allow_nan=False)+"\n")
    print(f"Finished {len(folds)} real-data folds")


if __name__ == "__main__":
    main()
