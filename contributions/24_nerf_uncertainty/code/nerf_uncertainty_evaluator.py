"""NeRF uncertainty evaluator for Contribution 24."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from nerf_uncertainty import NeRFConfig, NeRFUncertaintyMapper, TinyNeRF


# NumPy 2 renamed trapz to trapezoid and later removed the old name.
_trapezoid = np.trapezoid if hasattr(np, "trapezoid") else np.trapz


@dataclass
class NeRFUncertaintyResult:
    scenario: str
    brier_score: float
    ece: float
    ood_auroc: float
    exploration_precision_at_k: float
    planning_safety_gain: float

    def to_dict(self) -> dict:
        return {
            "scenario": self.scenario,
            "brier_score": self.brier_score,
            "ece": self.ece,
            "ood_auroc": self.ood_auroc,
            "exploration_precision_at_k": self.exploration_precision_at_k,
            "planning_safety_gain": self.planning_safety_gain,
        }


def _brier(probs: np.ndarray, labels: np.ndarray) -> float:
    return float(np.mean((probs - labels) ** 2))


def _ece(probs: np.ndarray, labels: np.ndarray, n_bins: int = 10) -> float:
    bins = np.linspace(0, 1, n_bins + 1)
    ece = 0.0
    for i in range(n_bins):
        m = (probs >= bins[i]) & (probs < bins[i + 1])
        if m.sum() == 0:
            continue
        ece += m.sum() / len(probs) * abs(labels[m].mean() - probs[m].mean())
    return float(ece)


def _auroc(pos_scores: np.ndarray, neg_scores: np.ndarray) -> float:
    all_s = np.concatenate([pos_scores, neg_scores])
    all_l = np.concatenate([np.ones(len(pos_scores)), np.zeros(len(neg_scores))])
    order = np.argsort(all_s)[::-1]
    tps = np.cumsum(all_l[order])
    fps = np.cumsum(1 - all_l[order])
    tpr = tps / max(1, tps[-1])
    fpr = fps / max(1, fps[-1])
    return float(abs(_trapezoid(tpr, fpr)))


def evaluate_nerf_uncertainty_case(
    scenario: str,
    seed: int = 24,
    ood_shift: bool = False,
) -> NeRFUncertaintyResult:
    rng = np.random.default_rng(seed)
    cfg = NeRFConfig(n_samples_coarse=16, hidden_dim=16, mc_passes=4)
    nerf = TinyNeRF(cfg, seed=seed)
    mapper = NeRFUncertaintyMapper(nerf=nerf, cfg=cfg)

    # In-distribution: render at positions inside [-1, 1]
    n = 20
    in_poses = []
    in_uncs = []
    for _ in range(n):
        pos = rng.uniform(-1, 1, 2).astype(np.float32)
        unc = mapper.uncertainty_at(pos)
        in_poses.append(pos)
        in_uncs.append(unc)

    # OOD: shifted far away
    shift = 8.0 if ood_shift else 0.5
    ood_uncs = []
    for _ in range(n):
        pos = rng.uniform(-1, 1, 2).astype(np.float32) + shift
        ood_uncs.append(mapper.uncertainty_at(pos))

    in_arr = np.array(in_uncs, dtype=np.float32)
    ood_arr = np.array(ood_uncs, dtype=np.float32)
    all_unc = np.concatenate([in_arr, ood_arr])
    all_labels = np.concatenate([np.zeros(n), np.ones(n)])
    mn, mx = all_unc.min(), all_unc.max() + 1e-8
    probs = (all_unc - mn) / (mx - mn)

    brier = _brier(probs, all_labels)
    ece = _ece(probs, all_labels)
    auroc = _auroc(ood_arr, in_arr)

    # Exploration precision@k
    k = 10
    top_k = np.argsort(all_unc)[::-1][:k]
    novel_labels = np.concatenate([np.zeros(n), np.ones(n)])
    prec_at_k = float(novel_labels[top_k].mean())

    # Planning safety gain
    baseline_path = rng.uniform(-2, 2, (10, 2)).astype(np.float32)
    safe_path = np.array(in_poses[:10], dtype=np.float32)
    base_uncs = np.array([mapper.uncertainty_at(p) for p in baseline_path])
    safe_uncs = np.array([mapper.uncertainty_at(p) for p in safe_path])
    thresh = float(np.median(all_unc))
    safety_gain = float(np.mean(safe_uncs < thresh)) - float(np.mean(base_uncs < thresh))

    return NeRFUncertaintyResult(
        scenario=scenario,
        brier_score=brier,
        ece=ece,
        ood_auroc=auroc,
        exploration_precision_at_k=prec_at_k,
        planning_safety_gain=safety_gain,
    )
