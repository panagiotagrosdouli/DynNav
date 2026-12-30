import sys
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("torch")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from trained_predictor import HISTORY, SIZE, TrainedOccupancyDiffusion, simulate  # noqa: E402


def test_training_beats_the_untrained_network_and_uses_the_history():
    rng = np.random.default_rng(0)
    movies = np.stack([simulate(rng) for _ in range(300)])
    model = TrainedOccupancyDiffusion(0)
    losses = model.fit(movies, steps=150, batch=32)
    assert np.mean(losses[-20:]) < 0.5 * np.mean(losses[:5])
    left, right = np.zeros((2, HISTORY, SIZE, SIZE), np.float32)
    left[:, 6:10, 1:4], right[:, 6:10, 12:15] = 1, 1
    a, b = model.predict(left, 8), model.predict(right, 8)
    assert a.min() >= 0 and a.max() <= 1
    assert a[:, :8].sum() > a[:, 8:].sum() and b[:, 8:].sum() > b[:, :8].sum()


def test_invalid_history_is_rejected():
    with pytest.raises(ValueError):
        TrainedOccupancyDiffusion().predict(np.zeros((HISTORY, SIZE, SIZE + 1)))
