"""C16 offline cross-session generalization, not a physical robot federation."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

TRAIN = ("static_0", "dynamics_0", "lt_changes_0")
TEST = "lt_changes_dynamics_0"
EXPECTED_DYNAMICS_SHA = "df4abb923df1bb1ff46326abab8667188f4bc17e7ae12ea16905e9d632470c58"


def prepare_sessions(sessions):
    """Use complete disjoint sessions; fit both scalers on training rows only."""
    if set(sessions) != set((*TRAIN, TEST)):
        raise ValueError("Exactly the four preregistered sessions are required")
    blocks = []
    for name in (*TRAIN, TEST):
        seq = np.asarray(sessions[name], dtype=np.float64)
        if seq.ndim != 2 or seq.shape[1] != 6 or len(seq) < 200:
            raise ValueError(f"Invalid aligned session shape: {name}")
        if not np.isfinite(seq).all() or np.any((seq[:, 5] < .015) | (seq[:, 5] > .4)):
            raise ValueError(f"Invalid aligned session values: {name}")
        blocks.append(seq)
    seq = np.concatenate(blocks)
    edges = np.cumsum([0] + [len(b) for b in blocks])
    clients = [np.arange(edges[i], edges[i + 1]) for i in range(len(TRAIN))]
    train = np.concatenate(clients)
    test = np.arange(edges[-2], edges[-1])
    X = np.column_stack((seq[:, 3] * seq[:, 5], seq[:, 4] * seq[:, 5], seq[:, 5]))
    Y = seq[:, :3]
    mx, my = X[train].mean(axis=0), Y[train].mean(axis=0)
    sx = np.maximum(X[train].std(axis=0), 1e-6)
    sy = np.maximum(Y[train].std(axis=0), 1e-6)
    return X, Y, (X - mx) / sx, (Y - my) / sy, clients, test, (mx, sx, my, sy)


def check_source_hashes(hashes):
    if set(hashes) != set((*TRAIN, TEST)) or len(set(hashes.values())) != 4:
        raise ValueError("Four distinct session hashes required")
    if hashes["dynamics_0"] != EXPECTED_DYNAMICS_SHA:
        raise ValueError("Known dynamics_0 source hash mismatch")
    if any(len(h) != 64 or any(c not in "0123456789abcdef" for c in h) for h in hashes.values()):
        raise ValueError("Invalid SHA-256 digest")


def file_sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def run(directory, outdir, rounds=60):
    from eval_real_dingo_pseudoclient_fedavg import (
        aligned_steps,
        centralized_fit,
        metric,
        offline_fedavg,
        read_original_bag,
    )
    if not 1 <= rounds <= 300:
        raise ValueError("Rounds must be 1..300")
    paths = {name: directory / f"{name}.bag" for name in (*TRAIN, TEST)}
    hashes = {name: file_sha(path) for name, path in paths.items()}
    check_source_hashes(hashes)
    sessions, provenance = {}, {}
    for name, path in paths.items():
        odom, commands = read_original_bag(path)
        sessions[name] = aligned_steps(odom, commands)
        provenance[name] = {"sha256": hashes[name], "odometry_messages": len(odom),
                            "command_messages": len(commands), "aligned_steps": len(sessions[name]),
                            "start_s": odom[0][0], "end_s": odom[-1][0]}
    intervals = sorted((p["start_s"], p["end_s"]) for p in provenance.values())
    if any(a[1] >= b[0] for a, b in zip(intervals, intervals[1:], strict=False)):
        raise ValueError("Source session time ranges overlap")
    X, Y, Xn, Yn, clients, test, norm = prepare_sessions(sessions)
    train = np.concatenate(clients)
    models = {"weighted_fedavg": offline_fedavg(Xn, Yn, clients, rounds=rounds, aggregation="weighted"),
              "uniform_fedavg": offline_fedavg(Xn, Yn, clients, rounds=rounds, aggregation="uniform"),
              "centralized": centralized_fit(Xn, Yn, train, rounds=rounds)}
    metrics = {name: metric((Xn[test] @ p["W"].T + p["b"]) * norm[3] + norm[2], Y[test])
               for name, p in models.items()}
    metrics["stationary"] = metric(np.zeros_like(Y[test]), Y[test])
    metrics["command_kinematics"] = metric(np.column_stack((X[test, 0], np.zeros(len(test)), X[test, 1])), Y[test])
    if not all(np.isfinite(v) and v >= 0 for m in metrics.values() for v in m.values()):
        raise ValueError("Invalid held-out metrics")
    report = {"evidence": "offline same-robot distinct-session motion regression",
              "train_sessions": list(TRAIN), "test_session": TEST, "rounds": rounds,
              "local_epochs": 3, "learning_rate": .025, "source_sessions": provenance,
              "test_steps": len(test), "metrics": metrics, "train_only_pooled_normalization": True,
              "estimated_parameter_payload_bytes_per_fedavg_model": rounds * len(clients) * 2 * 12 * 8,
              "actual_network_bytes_measured": False, "actual_robot_clients": 0,
              "differential_privacy_validated": False, "physical_robot_trials": 0}
    outdir.mkdir(parents=True, exist_ok=True)
    (outdir / "report.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    np.savez(outdir / "models.npz", **{f"{name}_{k}": v for name, p in models.items() for k, v in p.items()},
             x_mean=norm[0], x_std=norm[1], y_mean=norm[2], y_std=norm[3])
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("bag_directory", type=Path)
    p.add_argument("--output-dir", type=Path, required=True)
    p.add_argument("--rounds", type=int, default=60)
    a = p.parse_args()
    run(a.bag_directory, a.output_dir, a.rounds)


if __name__ == "__main__":
    main()
