"""NeRF uncertainty evaluator for Contribution 24."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from nerf_uncertainty import NeRFUncertaintyEstimator, NeRFConfig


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


def _brier_score(probs: np.ndarray, labels: np.ndarray) -> float:
    return float(np.mean((probs - labels) ** 2))


def _ece(probs: np.ndarray, labels: np.ndarray, n_bins: int = 10) -> float:
    bins = np.linspace(0, 1, n_bins + 1)
    ece = 0.0
    for i in range(n_bins):
        mask = (probs >= bins[i]) & (probs < bins[i + 1])
        if mask.sum() == 0:
            continue
        acc = labels[mask].mean()
        conf = probs[mask].mean()
        ece += mask.sum() / len(probs) * abs(acc - conf)
    return float(ece)


def _auroc(scores_pos: np.ndarray, scores_neg: np.ndarray) -> float:
    all_scores = np.concatenate([scores_pos, scores_neg])
    all_labels = np.concatenate([np.ones(len(scores_pos)), np.zeros(len(scores_neg))])
    order = np.argsort(all_scores)[::-1]
    tps = np.cumsum(all_labels[order])
    fps = np.cumsum(1 - all_labels[order])
    tpr = tps / max(1, tps[-1])
    fpr = fps / max(1, fps[-1])
    return float(np.trapz(tpr, fpr))


def evaluate_nerf_uncertainty_case(
    scenario: str,
    seed: int = 24,
    ood_shift: bool = False,
) -> NeRFUncertaintyResult:
    rng = np.random.default_rng(seed)
    estimator = NeRFUncertaintyEstimator(NeRFConfig(mc_dropout_passes=8), seed=seed)

    # In-distribution points (inside unit cube)
    in_dist = rng.uniform(-1, 1, (40, 3)).astype(np.float32)
    # OOD points (shifted far away)
    ood_shift_val = 5.0 if ood_shift else 0.5
    ood_pts = rng.uniform(-1, 1, (40, 3)).astype(np.float32) + ood_shift_val

    in_unc = estimator.ood_score(in_dist)
    ood_unc = estimator.ood_score(ood_pts)

    # Calibration: use uncertainty as confidence proxy
    all_unc = np.concatenate([in_unc, ood_unc])
    all_labels = np.concatenate([np.zeros(len(in_unc)), np.ones(len(ood_unc))])
    # Normalize to [0,1] for calibration metrics
    mn, mx = all_unc.min(), all_unc.max() + 1e-8
    probs = (all_unc - mn) / (mx - mn)
    brier = _brier_score(probs, all_labels)
    ece = _ece(probs, all_labels)
    auroc = _auroc(ood_unc, in_unc)

    # Exploration precision@k: top-k high-uncertainty points that are truly novel
    candidates = np.vstack([in_dist, ood_pts])
    priorities = estimator.exploration_priority(candidates)
    k = 10
    top_k = np.argsort(priorities)[::-1][:k]
    # Ground truth: second half is OOD (novel)
    novel_labels = np.concatenate([np.zeros(len(in_dist)), np.ones(len(ood_pts))])
    prec_at_k = float(novel_labels[top_k].mean())

    # Planning safety gain: safe path vs. uncertainty-guided path
    baseline_path = rng.uniform(-1, 1, (20, 3)).astype(np.float32)
    safe_path = in_dist[:20]
    baseline_safety = estimator.planning_safety(baseline_path)
    guided_safety = estimator.planning_safety(safe_path)
    safety_gain = guided_safety - baseline_safety

    return NeRFUncertaintyResult(
        scenario=scenario,
        brier_score=brier,
        ece=ece,
        ood_auroc=max(0.0, auroc),
        exploration_precision_at_k=prec_at_k,
        planning_safety_gain=safety_gain,
    )
