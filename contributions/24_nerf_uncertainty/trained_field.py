"""Radiance-field ensemble trained on rendered views of a planar scene (C24).

``nerf_uncertainty.TinyNeRF`` is untrained, and the older evaluator derives its
"uncertainty" from the label it is scored against. Here each ensemble member is
trained by volume rendering on colour only. Uncertainty is the spread of the
rendered depth, scored against the true depth of unseen views. The scene is a
2D slice with 1D images: a method test, not a 3D reconstruction.
"""

from __future__ import annotations

import numpy as np
import torch

BANDS, NEAR, FAR, SAMPLES = 4, 0.05, 3.0, 48


class DiscScene:
    """Coloured discs inside a striped circular wall."""

    def __init__(self, rng: np.random.Generator):
        count = int(rng.integers(2, 5))
        angle, radius = rng.uniform(0, 2 * np.pi, count), rng.uniform(0.0, 0.45, count)
        self.centres = np.column_stack([radius * np.cos(angle), radius * np.sin(angle)])
        self.radii = rng.uniform(0.1, 0.22, count)
        self.colours = rng.uniform(0.1, 1.0, (count, 3))
        self.phase = rng.uniform(0, 2 * np.pi, 3)
        self.wall = 1.3

    def cast(self, origin: np.ndarray, direction: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """True depth (N,) and colour (N, 3) for unit rays from inside the wall."""
        b = np.einsum("ij,ij->i", origin, direction)
        depth = -b + np.sqrt(b**2 - (origin**2).sum(1) + self.wall**2)
        hit = origin + depth[:, None] * direction
        theta = np.arctan2(hit[:, 1], hit[:, 0])[:, None]
        colour = 0.5 + 0.4 * np.sin(np.array([3, 5, 7]) * theta + self.phase)
        for centre, radius, paint in zip(self.centres, self.radii, self.colours, strict=True):
            rel = origin - centre
            b = np.einsum("ij,ij->i", rel, direction)
            disc = b**2 - (rel**2).sum(1) + radius**2
            t = -b - np.sqrt(np.maximum(disc, 0))
            closer = (disc > 0) & (t > 0) & (t < depth)
            depth = np.where(closer, t, depth)
            colour = np.where(closer[:, None], paint, colour)
        return depth, colour


def camera_rays(angle: float, radius: float = 0.85, pixels: int = 48, fov: float = 1.4):
    """Rays of a 1D camera on a circle, looking at the centre."""
    look = angle + np.pi + np.linspace(-fov / 2, fov / 2, pixels)
    origin = np.tile([radius * np.cos(angle), radius * np.sin(angle)], (pixels, 1))
    return origin, np.column_stack([np.cos(look), np.sin(look)])


class FieldEnsemble:
    """Independent coordinate networks evaluated together as batched matrices."""

    def __init__(self, members: int = 5, width: int = 48, seed: int = 0):
        self.members = members
        self.rng = torch.Generator().manual_seed(seed)
        sizes = [2 + 4 * BANDS, width, width, 4]
        self.layers = []
        for a, b in zip(sizes, sizes[1:], strict=False):
            weight = torch.randn((members, a, b), generator=self.rng) * (2 / a) ** 0.5
            self.layers += [weight.requires_grad_(), torch.zeros((members, 1, b), requires_grad=True)]

    def _field(self, points):
        scaled = [points] + [f(2.0**k * np.pi * points) for k in range(BANDS) for f in (torch.sin, torch.cos)]
        h = torch.cat(scaled, -1)
        for i in range(0, len(self.layers), 2):
            h = h @ self.layers[i] + self.layers[i + 1]
            if i + 2 < len(self.layers):
                h = torch.relu(h)
        return torch.nn.functional.softplus(h[..., 0] * 5), torch.sigmoid(h[..., 1:])

    def render(self, origin, direction, jitter: bool = False):
        """Colour, depth and depth variance per member: (E, N, 3), (E, N), (E, N)."""
        rays, edges = len(origin), torch.linspace(NEAR, FAR, SAMPLES + 1)
        offset = torch.rand((self.members, rays, SAMPLES), generator=self.rng) if jitter else 0.5
        t = edges[:-1] + offset * (edges[1] - edges[0])
        t = t.expand(self.members, rays, SAMPLES)
        points = origin[None, :, None] + t[..., None] * direction[None, :, None]
        density, colour = self._field(points.reshape(self.members, -1, 2))
        density = density.reshape(self.members, rays, SAMPLES)
        colour = colour.reshape(self.members, rays, SAMPLES, 3)
        alpha = 1 - torch.exp(-density * (edges[1] - edges[0]))
        clear = torch.cumprod(torch.cat([torch.ones_like(alpha[..., :1]), 1 - alpha + 1e-10], -1), -1)[..., :-1]
        weight = clear * alpha
        # Light that passes every sample is assigned to the far bound.
        rest = 1 - weight.sum(-1)
        depth = (weight * t).sum(-1) + rest * FAR
        variance = (weight * (t - depth[..., None]) ** 2).sum(-1) + rest * (FAR - depth) ** 2
        return (weight[..., None] * colour).sum(-2), depth, variance

    def fit(self, origin: np.ndarray, direction: np.ndarray, colour: np.ndarray, steps: int = 600, batch: int = 128):
        o, d, c = (torch.as_tensor(a, dtype=torch.float32) for a in (origin, direction, colour))
        optimizer = torch.optim.Adam(self.layers, lr=5e-3)
        schedule = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, steps)
        for _ in range(steps):
            rows = torch.randint(len(o), (batch,), generator=self.rng)
            loss = ((self.render(o[rows], d[rows], jitter=True)[0] - c[rows]) ** 2).mean((1, 2)).sum()
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
            schedule.step()
        return float(loss.detach()) / self.members

    @torch.no_grad()
    def predict(self, origin: np.ndarray, direction: np.ndarray) -> dict[str, np.ndarray]:
        o, d = (torch.as_tensor(a, dtype=torch.float32) for a in (origin, direction))
        colour, depth, variance = self.render(o, d)
        between, within = depth.var(0), variance.mean(0)
        # Law of total variance: disagreement between members plus spread inside them.
        return {"colour": colour.mean(0).numpy(), "depth": depth.mean(0).numpy(),
                "ensemble_std": depth.std(0).numpy(), "ray_std": within.sqrt().numpy(),
                "total_std": (between + within).sqrt().numpy()}
