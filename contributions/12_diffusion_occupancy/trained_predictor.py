"""Trained conditional diffusion model for short-horizon occupancy (C12).

``diffusion_occupancy.ScoreNetwork`` is an untrained stub that ignores its
conditioning frame. This module trains a small convolutional denoiser on
simulated moving obstacles and samples future occupancy from observed frames.
Simulation only: no recorded sensor data and no generalization claim.
"""

from __future__ import annotations

import numpy as np
import torch
from torch import nn

SIZE, HISTORY, HORIZON, STEPS = 16, 3, 3, 20


def simulate(rng: np.random.Generator, frames: int = HISTORY + HORIZON) -> np.ndarray:
    """Occupancy frames (T, SIZE, SIZE) of discs that move, jitter and bounce."""
    count = int(rng.integers(1, 4))
    pos = rng.uniform(2, SIZE - 2, (count, 2))
    angle = rng.uniform(0, 2 * np.pi, count)
    vel = rng.uniform(0.3, 1.3, count)[:, None] * np.stack([np.cos(angle), np.sin(angle)], 1)
    radius = rng.uniform(1.0, 2.0, count)
    axis = np.arange(SIZE) + 0.5
    x, y = np.meshgrid(axis, axis)
    movie = []
    for _ in range(frames):
        near = [np.hypot(x - p[0], y - p[1]) <= r for p, r in zip(pos, radius, strict=True)]
        movie.append(np.any(near, 0))
        vel += rng.normal(0, 0.1, vel.shape)
        pos += vel
        out = (pos < 1) | (pos > SIZE - 1)
        vel[out] *= -1
        pos = np.clip(pos, 1, SIZE - 1)
    return np.asarray(movie, dtype=np.float32)


class Denoiser(nn.Module):
    def __init__(self, width: int = 48):
        super().__init__()
        self.time = nn.Embedding(STEPS, width)
        self.inp = nn.Conv2d(1 + HISTORY, width, 3, padding=1)
        self.body = nn.ModuleList(nn.Conv2d(width, width, 3, padding=d, dilation=d) for d in (1, 2, 4, 1))
        self.out = nn.Conv2d(width, 1, 1)

    def forward(self, x, t, history):
        h = self.inp(torch.cat([x, history], 1)) + self.time(t)[:, :, None, None]
        for layer in self.body:
            h = h + layer(torch.nn.functional.silu(h))
        return self.out(torch.nn.functional.silu(h))


class TrainedOccupancyDiffusion:
    """DDPM over the future frame that predicts the clean frame directly."""

    def __init__(self, seed: int = 0):
        torch.manual_seed(seed)
        self.net = Denoiser()
        self.betas = torch.linspace(1e-3, 0.35, STEPS)
        self.keep = torch.cumprod(1 - self.betas, 0)
        self.generator = torch.Generator().manual_seed(seed)

    def fit(self, movies: np.ndarray, steps: int = 3000, batch: int = 64) -> list[float]:
        data = torch.from_numpy(movies) * 2 - 1
        optimizer = torch.optim.Adam(self.net.parameters(), lr=1e-3)
        schedule = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, steps)
        losses = []
        for _ in range(steps):
            rows = data[torch.randint(len(data), (batch,), generator=self.generator)]
            clean, history = rows[:, -1:], rows[:, :HISTORY]
            t = torch.randint(STEPS, (batch,), generator=self.generator)
            keep = self.keep[t][:, None, None, None]
            noisy = keep.sqrt() * clean + (1 - keep).sqrt() * torch.randn(clean.shape, generator=self.generator)
            loss = ((self.net(noisy, t, history) - clean) ** 2).mean()
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
            schedule.step()
            losses.append(float(loss.detach()))
        return losses

    @torch.no_grad()
    def predict(self, history: np.ndarray, samples: int = 32) -> np.ndarray:
        """Per-cell occupancy probability: the mean of sampled futures."""
        history = np.asarray(history, dtype=np.float32)
        if history.shape != (HISTORY, SIZE, SIZE) or not np.isfinite(history).all():
            raise ValueError(f"expected {HISTORY} finite frames of {SIZE}x{SIZE}")
        cond = torch.from_numpy(history)[None].expand(samples, -1, -1, -1) * 2 - 1
        x = torch.randn((samples, 1, SIZE, SIZE), generator=self.generator)
        for t in reversed(range(STEPS)):
            clean = self.net(x, torch.full((samples,), t), cond).clamp(-1, 1)
            if t == 0:
                x = clean
                break
            keep, before, beta = self.keep[t], self.keep[t - 1], self.betas[t]
            mean = (before.sqrt() * beta * clean + (1 - beta).sqrt() * (1 - before) * x) / (1 - keep)
            noise = torch.randn(x.shape, generator=self.generator)
            x = mean + (beta * (1 - before) / (1 - keep)).sqrt() * noise
        return ((x[:, 0] + 1) / 2).clamp(0, 1).mean(0).numpy()
