"""Frozen real-recorded MR.CLAM models; read-only simulated odometry transfer."""
import hashlib
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "evidence/mrclam_cross_robot_learning_2026-12-15.json"
EXPECTED_BLOB = "a66419ac4e5afabaab821e843c525bb09d713be3"
FEATURES = ["intercept", "previous_vx_m_s", "previous_vy_m_s", "last_vx_m_s", "last_vy_m_s"]
MODELS = ("centralized", "weighted_fedavg", "uniform_fedavg")


def load_models(path=EVIDENCE):
    raw = Path(path).read_bytes()
    blob = hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
    if blob != EXPECTED_BLOB:
        raise ValueError("recorded model source hash mismatch")
    evidence = json.loads(raw)
    if (evidence["training"]["features"] != FEATURES
            or evidence["training"]["validation_used_for_selection"] is not False
            or evidence["train_robots"] != [1, 2, 3]
            or evidence["validation_robot"] != 4 or evidence["test_robot"] != 5):
        raise ValueError("recorded model protocol mismatch")
    weights = {k: np.asarray(evidence["models"][k], dtype=float) for k in MODELS}
    if any(w.shape != (2, 5) or not np.isfinite(w).all() for w in weights.values()):
        raise ValueError("invalid frozen weights")
    return weights, hashlib.sha256(raw).hexdigest()


def evaluate_odometry(stamps_ns, xy, weights):
    stamps = np.asarray(stamps_ns, dtype=np.int64)
    xy = np.asarray(xy, dtype=float)
    if (stamps.ndim != 1 or len(stamps) < 4 or xy.shape != (len(stamps), 2)
            or not np.isfinite(xy).all() or np.any(np.diff(stamps) <= 0)):
        raise ValueError("invalid odometry")
    # Relative integer time avoids loss of precision in ROS epoch stamps.
    t = (stamps - stamps[0]) / 1e9
    seconds = np.arange(0, int(np.floor(t[-1])) + 1, dtype=float)
    sampled = np.full((len(seconds), 2), np.nan)
    for i, sec in enumerate(seconds):
        j = int(np.searchsorted(t, sec))
        if j < len(t) and t[j] == sec:
            sampled[i] = xy[j]
        elif 0 < j < len(t) and t[j] - t[j-1] <= .25:
            f = (sec - t[j-1]) / (t[j] - t[j-1])
            sampled[i] = xy[j-1] + f * (xy[j] - xy[j-1])
    rows = []
    for i in range(2, len(seconds)-1, 4):
        positions = sampled[i-2:i+2]
        if not np.isfinite(positions).all():
            continue
        v = np.diff(positions, axis=0)
        x = np.r_[1., v[0], v[1]]
        preds = {k: (w @ x).tolist() for k, w in weights.items()}
        preds.update(stationary=[0., 0.], persistence=v[1].tolist())
        rows.append({"stamp_ns": int(stamps[0])+i*10**9, "features": x.tolist(),
                     "target_odom_velocity_m_s": v[2].tolist(), "predictions": preds})
    if len(rows) < 3:
        raise ValueError("fewer than three nonoverlapping valid windows")
    metrics = {}
    for k in rows[0]["predictions"]:
        errors = np.array([np.linalg.norm(np.array(r["predictions"][k]) -
                                          r["target_odom_velocity_m_s"]) for r in rows])
        if not np.isfinite(errors).all():
            raise ValueError("nonfinite prediction errors")
        metrics[k] = {"n": len(errors), "vector_mae_m_s": float(errors.mean()),
                      "vector_rmse_m_s": float(np.sqrt(np.mean(errors**2)))}
    return {"windows": rows, "metrics": metrics,
            "observed_odom_displacement_m": float(np.linalg.norm(xy[-1]-xy[0])),
            "maximum_observed_step_speed_m_s": float(np.max(np.linalg.norm(np.diff(xy, axis=0), axis=1)/np.diff(t)))}
