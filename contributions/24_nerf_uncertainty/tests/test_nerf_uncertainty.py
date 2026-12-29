"""Tests for C24: NeRF Uncertainty Mapper."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
import pytest

from nerf_uncertainty import NeRFConfig, NeRFUncertaintyMapper, TinyNeRF, PositionalEncoder


@pytest.fixture
def cfg():
    return NeRFConfig(n_samples_coarse=8, n_samples_fine=16, hidden_dim=16)


@pytest.fixture
def nerf(cfg):
    return TinyNeRF(cfg)


@pytest.fixture
def mapper(nerf, cfg):
    return NeRFUncertaintyMapper(nerf=nerf, cfg=cfg)


def test_positional_encoder_shape():
    enc = PositionalEncoder(L=4)
    x = np.array([1.0, 2.0, 3.0])
    out = enc.encode(x)
    assert out.ndim == 1
    assert out.shape[0] > x.shape[0]


def test_tiny_nerf_query(nerf):
    pts = np.random.randn(5, 3)
    dirs = np.random.randn(5, 3)
    dirs /= np.linalg.norm(dirs, axis=1, keepdims=True)
    colour, sigma = nerf.query(pts, dirs)
    assert sigma.shape == (5,)
    assert colour.shape == (5, 3)
    assert np.all(sigma >= 0)


def test_render_ray_returns_triple(nerf):
    origin = np.array([0.0, 0.0, 2.0])
    direction = np.array([0.0, 0.0, -1.0])
    result = nerf.render_ray(origin, direction)
    assert len(result) == 3
    depth, colour, uncertainty = result
    assert uncertainty >= 0.0


def test_mapper_uncertainty_map_shape(mapper):
    poses = [np.eye(4) for _ in range(3)]
    umap = mapper.build_uncertainty_map(camera_poses=poses, height=1.5)
    assert umap.ndim == 2
    assert np.all(umap >= 0)


def test_mapper_default_construction():
    m = NeRFUncertaintyMapper()
    assert m.nerf is not None
    assert m.cfg is not None


def test_nerf_config_defaults():
    cfg = NeRFConfig()
    assert cfg.pos_encoding_L >= 1
    assert cfg.hidden_dim > 0
    assert cfg.n_samples_coarse > 0
