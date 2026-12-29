"""NeRF-derived uncertainty estimation for DynNav Contribution 24.

Provides TinyNeRF, NeRFUncertaintyMapper, PositionalEncoder, and NeRFConfig.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np


@dataclass
class NeRFConfig:
    pos_encoding_L: int = 6
    hidden_dim: int = 64
    n_samples_coarse: int = 64
    n_samples_fine: int = 128
    mc_passes: int = 8
    dropout_rate: float = 0.1
    near: float = 0.5
    far: float = 5.0


class PositionalEncoder:
    """Positional encoding: (x, sin(2^0 π x), cos(2^0 π x), ...)."""

    def __init__(self, L: int = 6) -> None:
        self.L = L

    def encode(self, x: np.ndarray) -> np.ndarray:
        out = [x.ravel() if x.ndim > 0 else np.array([x])]
        xf = x.ravel() if x.ndim > 0 else np.array([x])
        for l in range(self.L):
            freq = (2.0 ** l) * math.pi
            out.append(np.sin(freq * xf))
            out.append(np.cos(freq * xf))
        return np.concatenate(out)


class _Linear:
    def __init__(self, in_d: int, out_d: int, rng: np.random.Generator) -> None:
        self.W = rng.standard_normal((out_d, in_d)).astype(np.float32) * math.sqrt(2 / in_d)
        self.b = np.zeros(out_d, dtype=np.float32)
        self.dropout_mask: np.ndarray | None = None

    def __call__(self, x: np.ndarray, dropout: float = 0.0) -> np.ndarray:
        h = np.maximum(0, x @ self.W.T + self.b)
        if dropout > 0.0:
            mask = (np.random.rand(*h.shape) > dropout).astype(np.float32)
            h = h * mask
        return h


class TinyNeRF:
    """Small MLP-based NeRF for density and color prediction."""

    def __init__(self, cfg: NeRFConfig | None = None, seed: int = 24) -> None:
        self.cfg = cfg or NeRFConfig()
        rng = np.random.default_rng(seed)
        enc_dim = 3 * (1 + 2 * self.cfg.pos_encoding_L)
        dir_dim = 3 * (1 + 2 * self.cfg.pos_encoding_L)
        H = self.cfg.hidden_dim
        self.enc = PositionalEncoder(self.cfg.pos_encoding_L)
        self.layers = [_Linear(enc_dim, H, rng), _Linear(H, H, rng), _Linear(H, H, rng)]
        self.sigma_out = _Linear(H, 1, rng)
        self.color_layer = _Linear(H + dir_dim, H // 2, rng)
        self.color_out_W = rng.standard_normal((3, H // 2)).astype(np.float32) * 0.01
        self.color_out_b = np.zeros(3, dtype=np.float32)

    def query(
        self,
        pts: np.ndarray,
        dirs: np.ndarray,
        dropout: float = 0.0,
    ) -> tuple[np.ndarray, np.ndarray]:
        """Return (color [N,3], sigma [N,])."""
        N = len(pts)
        colors = np.zeros((N, 3), dtype=np.float32)
        sigmas = np.zeros(N, dtype=np.float32)
        for i in range(N):
            x = self.enc.encode(pts[i])
            h = x.astype(np.float32)
            for layer in self.layers:
                h = layer(h, dropout)
            sigma = float(np.maximum(0, self.sigma_out(h)).ravel()[0])
            sigmas[i] = sigma
            d = self.enc.encode(dirs[i]).astype(np.float32)
            hd = np.concatenate([h, d])
            hc = self.color_layer(hd)
            color = 1 / (1 + np.exp(-(hc @ self.color_out_W.T + self.color_out_b)))
            colors[i] = color
        return colors, sigmas

    def render_ray(
        self,
        origin: np.ndarray,
        direction: np.ndarray,
        n_samples: int | None = None,
    ) -> tuple[float, np.ndarray, float]:
        """Return (depth, color, uncertainty) for one ray."""
        cfg = self.cfg
        n = n_samples or cfg.n_samples_coarse
        t_vals = np.linspace(cfg.near, cfg.far, n, dtype=np.float32)
        pts = origin + t_vals[:, None] * direction
        dirs = np.tile(direction / (np.linalg.norm(direction) + 1e-8), (n, 1)).astype(np.float32)

        colors, sigmas = self.query(pts.astype(np.float32), dirs)

        # MC dropout passes for uncertainty
        K = min(4, cfg.mc_passes)
        density_samples = np.stack([self.query(pts.astype(np.float32), dirs, dropout=cfg.dropout_rate)[1] for _ in range(K)])
        uncertainty = float(density_samples.var(0).mean())

        deltas = np.diff(t_vals, append=t_vals[-1] + 1e-3)
        alpha = 1 - np.exp(-sigmas * deltas)
        trans = np.cumprod(np.concatenate([[1.0], 1 - alpha[:-1]]))
        weights = alpha * trans
        depth = float((weights * t_vals).sum())
        color = (weights[:, None] * colors).sum(0)
        return depth, color, uncertainty


class NeRFUncertaintyMapper:
    """Builds 2D uncertainty maps from NeRF rendering across camera poses."""

    def __init__(self, nerf: TinyNeRF | None = None, cfg: NeRFConfig | None = None) -> None:
        self.cfg = cfg or NeRFConfig()
        self.nerf = nerf or TinyNeRF(self.cfg)

    def build_uncertainty_map(
        self,
        camera_poses: list[np.ndarray],
        height: float = 1.5,
        grid_size: int = 16,
    ) -> np.ndarray:
        """Return (grid_size, grid_size) uncertainty map."""
        unc_map = np.zeros((grid_size, grid_size), dtype=np.float32)
        for i in range(grid_size):
            for j in range(grid_size):
                origin = np.array([i / grid_size * 4 - 2, j / grid_size * 4 - 2, height], dtype=np.float32)
                direction = np.array([0.0, 0.0, -1.0], dtype=np.float32)
                _, _, unc = self.nerf.render_ray(origin, direction, n_samples=min(16, self.cfg.n_samples_coarse))
                unc_map[i, j] = unc
        return unc_map

    def uncertainty_at(self, pos: np.ndarray) -> float:
        """Point uncertainty estimate via rendering."""
        origin = np.array([float(pos[0]), float(pos[1]), 1.5], dtype=np.float32)
        direction = np.array([0.0, 0.0, -1.0], dtype=np.float32)
        _, _, unc = self.nerf.render_ray(origin, direction, n_samples=16)
        return unc
