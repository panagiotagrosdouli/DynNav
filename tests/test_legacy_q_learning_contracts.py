import pytest
from core.advanced_planners import GridWorldEnv, QLearningAgent, evaluate_agent, extract_policy_path


def test_noncontiguous_actions():
    agent = QLearningAgent([10, 20], alpha=1, epsilon=0)
    agent.update((0, 0), 20, 5, (1, 0), True)
    assert agent.select_action((0, 0)) == 20


def test_greedy_evaluation_preserves_epsilon():
    env = GridWorldEnv(2, 1, (0, 0), (1, 0))
    agent = QLearningAgent(env.action_space, epsilon=1)
    agent.q["0_0"][1] = 5
    assert evaluate_agent(env, agent, n_episodes=5, max_steps=1)["success_rate"] == 1
    assert extract_policy_path(env, agent, max_steps=1) == [(0, 0), (1, 0)]
    assert agent.epsilon == 1


def test_initial_terminal_state():
    env = GridWorldEnv(1, 1, (0, 0), (0, 0))
    agent = QLearningAgent(env.action_space)
    assert env.step(0)[:3] == ((0, 0), 0.0, True)
    assert extract_policy_path(env, agent) == [(0, 0)]
    assert evaluate_agent(env, agent)["mean_steps_successful"] == 0


@pytest.mark.parametrize("epsilon", [-1, 2, float("nan")])
def test_invalid_hyperparameter(epsilon):
    with pytest.raises(ValueError):
        QLearningAgent([0, 1], epsilon=epsilon)


def test_invalid_action_and_endpoint():
    with pytest.raises(ValueError):
        GridWorldEnv(2, 2, (0, 0), (2, 1))
    env = GridWorldEnv(2, 2, (0, 0), (1, 1))
    with pytest.raises(ValueError):
        env.step(9)
