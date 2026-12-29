"""NeRF-derived uncertainty estimation for DynNav Contribution 24."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np


@dataclass
class NeRFConfig:
    hidden_dim: int = 64
    n_layers: int = 4
    pos_enc_L: int = 6
    n_samples: int = 64
    mc_dropout_passes: int = 8
    dropout_rate: float = 0.1


class PositionalEncoding:
    def __init__(self, L: int = 6) -> None:
        self.L = L

    def encode(self, x: np.ndarray) -> np.ndarray:
        out = [x]
        for l in range(self.L):
            freq = 2.0 ** l * math.pi
            out.append(np.sin(freq * x))
            out.append(np.cos(freq * x))
        return np.concatenate(out, axis=-1)


class _Layer:
    def __init__(self, in_dim: int, out_dim: int, rng: np.random.Generator, dropout_rate: float = 0.1) -> None:
        scale = math.sqrt(2 / in_dim)
        self.W = rng.standard_normal((out_dim, in_dim)).astype(np.float32) * scale
        self.b = np.zeros(out_dim, dtype=np.float32)
        self.dropout_rate = dropout_rate

    def forward(self, x: np.ndarray, training: bool = False) -> np.ndarray:
        h = np.maximum(0, x @ self.W.T + self.b)
        if training and self.dropout_rate > 0:
            mask = (np.random.rand(*h.shape) > self.dropout_rate).astype(np.float32)
            h = h * mask / (1 - self.dropout_rate + 1e-8)
        return h


class NeRFUncertaintyEstimator:
    """Estimates uncertainty from a NeRF-style implicit scene representation."""

    def __init__(self, cfg: NeRFConfig | None = None, seed: int = 24) -> None:
        self.cfg = cfg or NeRFConfig()
        self.enc = PositionalEncoding(self.cfg.pos_enc_L)
        rng = np.random.default_rng(seed)

        in_dim = 3 * (1 + 2 * self.cfg.pos_enc_L)
        self.layers = []
        dim = in_dim
        for _ in range(self.cfg.n_layers):
            self.layers.append(_Layer(dim, self.cfg.hidden_dim, rng, self.cfg.dropout_rate))
            dim = self.cfg.hidden_dim
        # output: [density, r, g, b]
        self.out_W = rng.standard_normal((4, dim)).astype(np.float32) * 0.1
        self.out_b = np.zeros(4, dtype=np.float32)

    def _forward_once(self, pos: np.ndarray, training: bool = False) -> np.ndarray:
        x = self.enc.encode(pos)
        for layer in self.layers:
            x = layer.forward(x, training=training)
        out = x @ self.out_W.T + self.out_b
        density = np.maximum(0, out[..., 0])
        color = 1 / (1 + np.exp(-out[..., 1:]))
        return np.concatenate([density[..., None], color], axis=-1)

    def render_uncertainty(self, positions: np.ndarray) -> dict[str, np.ndarray]:
        """MC-dropout uncertainty estimate over positions."""
        K = self.cfg.mc_dropout_passes
        preds = np.stack([self._forward_once(positions, training=True) for _ in range(K)])
        mean = preds.mean(0)
        var = preds.var(0)
        density_unc = var[..., 0]
        color_unc = var[..., 1:].mean(-1)
        combined = density_unc + color_unc
        return {
            "mean_density": mean[..., 0],
            "mean_color": mean[..., 1:],
            "density_uncertainty": density_unc,
            "color_uncertainty": color_unc,
            "combined_uncertainty": combined,
        }

    def ood_score(self, positions: np.ndarray) -> np.ndarray:
        """Higher score = more out-of-distribution."""
        result = self.render_uncertainty(positions)
        return result["combined_uncertainty"]

    def exploration_priority(self, candidate_positions: np.ndarray) -> np.ndarray:
        """Return priority scores (higher = more worth exploring)."""
        unc = self.ood_score(candidate_positions)
        return unc / (unc.max() + 1e-8)

    def planning_safety(self, path_positions: np.ndarray, threshold: float = 0.5) -> float:
        """Fraction of path with uncertainty below threshold."""
        unc = self.ood_score(path_positions)
        return float(np.mean(unc < threshold))
