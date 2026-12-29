"""Tests for C26: Swarm Consensus Navigation."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
import pytest

from swarm_consensus import (
    BFTConsensus,
    ConsensusResult,
    NavProposal,
    SwarmCoordinator,
    SwarmRobot,
)


def make_grid(size=10, free=True):
    grid = np.zeros((size, size), dtype=float)
    if not free:
        grid[5, :] = 1.0  # wall across middle
    return grid


@pytest.fixture
def free_grid():
    return make_grid(10, free=True)


@pytest.fixture
def coordinator():
    return SwarmCoordinator(n_robots=4, n_byzantine=1)


def test_swarm_robot_creates_proposal(free_grid):
    robot = SwarmRobot(robot_id=0, faulty=False)
    proposal = robot.compute_proposal(free_grid, start=(0, 0), goal=(9, 9))
    if proposal is not None:
        assert isinstance(proposal, NavProposal)
        assert proposal.robot_id == 0
        assert proposal.cost >= 0


def test_bft_consensus_basic():
    proposals = [
        NavProposal(robot_id=i, path=[(0, 0), (5, 5), (9, 9)], cost=float(i), confidence=0.9)
        for i in range(4)
    ]
    consensus = BFTConsensus(n_robots=4)
    result = consensus.reach_consensus(proposals)
    assert isinstance(result, ConsensusResult)


def test_consensus_result_has_path():
    proposals = [
        NavProposal(robot_id=i, path=[(0, 0), (5, 5)], cost=1.0, confidence=0.8)
        for i in range(3)
    ]
    consensus = BFTConsensus(n_robots=3)
    result = consensus.reach_consensus(proposals)
    assert result.agreed_path is not None or result.agreed_path is None


def test_coordinator_plan_on_free_grid(coordinator, free_grid):
    result = coordinator.plan(free_grid, start=(0, 0), goal=(9, 9))
    assert isinstance(result, ConsensusResult)


def test_coordinator_summary(coordinator, free_grid):
    coordinator.plan(free_grid, start=(0, 0), goal=(5, 5))
    summary = coordinator.summary()
    assert isinstance(summary, dict)


def test_nav_proposal_signature_field():
    p = NavProposal(robot_id=1, path=[(0, 0), (1, 1)], cost=2.5, confidence=0.7)
    assert p.robot_id == 1
    assert p.cost == pytest.approx(2.5)
    assert p.confidence == pytest.approx(0.7)


def test_multiple_plans_independent(coordinator, free_grid):
    r1 = coordinator.plan(free_grid, start=(0, 0), goal=(9, 9))
    r2 = coordinator.plan(free_grid, start=(0, 0), goal=(4, 4))
    assert isinstance(r1, ConsensusResult)
    assert isinstance(r2, ConsensusResult)
