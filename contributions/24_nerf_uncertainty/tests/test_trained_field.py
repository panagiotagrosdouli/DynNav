import sys
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("torch")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from trained_field import DiscScene, FieldEnsemble, camera_rays  # noqa: E402


def test_ray_casting_hits_the_disc_and_the_wall():
    scene = DiscScene(np.random.default_rng(0))
    scene.centres, scene.radii, scene.colours = np.array([[0.0, 0.0]]), np.array([0.2]), np.array([[1.0, 0.0, 0.0]])
    depth, colour = scene.cast(np.array([[-1.0, 0.0], [-1.0, 0.0]]), np.array([[1.0, 0.0], [-1.0, 0.0]]))
    assert depth == pytest.approx([0.8, 0.3])
    assert colour[0] == pytest.approx([1.0, 0.0, 0.0])


def test_training_on_colour_reduces_depth_error():
    scene = DiscScene(np.random.default_rng(1))
    rays = [camera_rays(a, pixels=32) for a in np.linspace(0, 6.0, 20)]
    origin, direction = map(np.concatenate, zip(*rays, strict=True))
    depth, colour = scene.cast(origin, direction)
    field = FieldEnsemble(members=2, seed=0)
    before = np.abs(field.predict(origin, direction)["depth"] - depth).mean()
    field.fit(origin, direction, colour, steps=300)
    after = field.predict(origin, direction)
    assert np.abs(after["depth"] - depth).mean() < 0.6 * before
    assert np.all(after["ensemble_std"] >= 0) and np.all(np.isfinite(after["ray_std"]))
