import numpy as np
import pytest

torch = pytest.importorskip("torch")
from core.online_update_heuristic import online_update, HeuristicNet


@pytest.mark.parametrize("target_shape", [(4,), (4, 1)])
def test_separate_checkpoint(tmp_path, target_shape):
    model = tmp_path / "model.pt"
    log = tmp_path / "log.npz"
    output = tmp_path / "updated.pt"
    torch.save(HeuristicNet(input_dim=2).state_dict(), model)
    original = model.read_bytes()
    np.savez(log, X=np.ones((4, 2)), y=np.ones(target_shape))
    online_update(model, log, epochs=1, output_path=output)
    assert output.exists()
    assert model.read_bytes() == original


@pytest.mark.parametrize("y", [np.ones((4, 2)), np.full(4, np.nan)])
def test_invalid_samples_preserve_checkpoint(tmp_path, y):
    model = tmp_path / "model.pt"
    log = tmp_path / "log.npz"
    model.write_bytes(b"original")
    np.savez(log, X=np.ones((4, 2)), y=y)
    with pytest.raises(ValueError):
        online_update(model, log)
    assert model.read_bytes() == b"original"


def test_log_overwrite_rejected(tmp_path):
    log = tmp_path / "log.npz"
    np.savez(log, X=np.ones((4, 2)), y=np.ones(4))
    with pytest.raises(ValueError):
        online_update(tmp_path / "model.pt", log, output_path=log)
