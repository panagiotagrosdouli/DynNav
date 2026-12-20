import math
import os
import tempfile
from pathlib import Path
from importlib import import_module

import numpy as np
import torch
from torch import nn
from torch.utils.data import TensorDataset, DataLoader

HeuristicNet = import_module("contributions.01_learned_astar.code.learned_heuristic").HeuristicNet


def online_update(model_path: str = "heuristic_net_rich.pt",
                  log_path: str = "heuristic_logs.npz",
                  epochs: int = 3,
                  lr: float = 1e-4,
                  batch_size: int = 128, *, output_path=None):
    """
    Online fine-tuning του heuristic μοντέλου πάνω στα logged samples.
    """
    if not all(isinstance(v, int) and not isinstance(v, bool) and v > 0 for v in (epochs, batch_size)):
        raise ValueError("epochs and batch_size must be positive integers")
    if not math.isfinite(lr) or lr <= 0:
        raise ValueError("lr must be finite and positive")
    destination = Path(output_path) if output_path is not None else Path(model_path)
    log = Path(log_path)
    if destination.resolve() == log.resolve() or (destination.exists() and log.exists() and destination.samefile(log)):
        raise ValueError("output must not overwrite training logs")
    with np.load(log_path, allow_pickle=False) as data:
        X = np.asarray(data["X"], dtype=np.float32)
        y = np.asarray(data["y"], dtype=np.float32)
    if X.ndim != 2 or not X.size or y.shape not in ((len(X),), (len(X), 1)):
        raise ValueError("expected nonempty X[N,D] and y[N] or y[N,1]")
    if not np.all(np.isfinite(X)) or not np.all(np.isfinite(y)):
        raise ValueError("training samples must be finite")

    print(f"[ONLINE] Loaded {X.shape[0]} samples from {log_path}")
    input_dim = X.shape[1]

    model = HeuristicNet(input_dim=input_dim)
    model.load_state_dict(torch.load(model_path, map_location="cpu", weights_only=True))
    model.train()

    X_t = torch.tensor(X, dtype=torch.float32)
    y_t = torch.tensor(y, dtype=torch.float32).reshape(-1, 1)

    dataset = TensorDataset(X_t, y_t)
    loader = DataLoader(dataset, batch_size=batch_size, shuffle=True)

    opt = torch.optim.Adam(model.parameters(), lr=lr)
    loss_fn = nn.MSELoss()

    for ep in range(epochs):
        losses = []
        for xb, yb in loader:
            pred = model(xb)
            loss = loss_fn(pred, yb)
            if not torch.isfinite(loss):
                raise ValueError("nonfinite training loss")
            opt.zero_grad()
            loss.backward()
            opt.step()
            losses.append(loss.item())
        print(f"[ONLINE] Epoch {ep+1}/{epochs} loss={np.mean(losses):.4f}")

    if not all(torch.isfinite(p).all() for p in model.parameters()):
        raise ValueError("nonfinite model parameters")
    fd, temporary = tempfile.mkstemp(prefix=".heuristic-", suffix=".pt", dir=destination.parent)
    os.close(fd)
    try:
        torch.save(model.state_dict(), temporary)
        os.replace(temporary, destination)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    print(f"[ONLINE] Updated model saved to {destination}")


if __name__ == "__main__":
    online_update()
