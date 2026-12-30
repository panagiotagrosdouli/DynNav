import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from federated_nav import FederatedRobotClient, FederatedServer, FedNavConfig, NavModel  # noqa: E402


def test_rounds_learn_from_supplied_experience():
    config = FedNavConfig(n_robots=3, input_dim=4, local_epochs=2, lr=0.05)
    rng = np.random.default_rng(0)
    policy = rng.normal(0, 0.5, (2, 4))
    server = FederatedServer(NavModel.random_init(4, 2), config)
    clients = [FederatedRobotClient(i, server.global_model, config) for i in range(3)]
    for client in clients:
        x = rng.normal(size=(40, 4))
        client.set_experience(x, np.tanh(x @ policy.T))
    before = np.linalg.norm(server.global_model.W - policy)
    for _ in range(10):
        server.run_recorded_round(clients)
    assert np.linalg.norm(server.global_model.W - policy) < 0.2 * before


@pytest.mark.parametrize("features, targets", [
    (np.zeros((0, 4)), np.zeros((0, 2))), (np.zeros((3, 5)), np.zeros((3, 2))),
    (np.zeros((3, 4)), np.zeros((2, 2))), (np.full((3, 4), np.nan), np.zeros((3, 2)))])
def test_malformed_experience_is_rejected(features, targets):
    config = FedNavConfig(input_dim=4)
    with pytest.raises(ValueError):
        FederatedRobotClient(0, NavModel.random_init(4, 2), config).set_experience(features, targets)
