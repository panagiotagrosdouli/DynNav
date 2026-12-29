"""
Advanced Path Planning Module

Περιέχει:
  7) RL-based Path Planning (GridWorld + Q-learning)
  8) Sampling-based Planners (PRM / RRT)
  9) RL Model Comparison / Evaluation
"""

import math
import random
from collections import defaultdict
from dataclasses import dataclass

import numpy as np

# ============================================================
# 7) RL-BASED PATH PLANNING (GRIDWORLD + Q-LEARNING)
# ============================================================

class GridWorldEnv:
    """
    Απλό 2D GridWorld περιβάλλον για path planning με εμπόδια.
    State = (x, y)
    Actions = 0: up, 1: right, 2: down, 3: left
    """

    def __init__(self, width=10, height=10, start=(0, 0), goal=(9, 9), obstacles=None):
        self.width = width
        self.height = height
        self.start = start
        self.goal = goal
        self.obstacles = set(obstacles) if obstacles is not None else set()
        if not all(isinstance(v, int | np.integer) and v > 0 for v in (width, height)):
            raise ValueError("invalid grid dimensions")
        for point in (start, goal):
            if not (len(point) == 2 and all(isinstance(v, int | np.integer) for v in point)
                    and 0 <= point[0] < width and 0 <= point[1] < height
                    and point not in self.obstacles):
                raise ValueError("invalid grid endpoint")
        self.action_space = [0, 1, 2, 3]
        self.state = self.start

    def reset(self):
        self.state = self.start
        return self.state

    def step(self, action):
        if action not in self.action_space:
            raise ValueError("invalid action")
        if self.state == self.goal:
            return self.state, 0.0, True, {}
        x, y = self.state

        if action == 0:      # up
            y = max(0, y - 1)
        elif action == 1:    # right
            x = min(self.width - 1, x + 1)
        elif action == 2:    # down
            y = min(self.height - 1, y + 1)
        elif action == 3:    # left
            x = max(0, x - 1)

        next_state = (x, y)

        # Αν πέσουμε σε εμπόδιο, μικρό penalty και δεν κινείται
        if next_state in self.obstacles:
            reward = -5.0
            next_state = self.state
        else:
            # Basic reward shaping: αρνητικό βήμα, θετικό όταν πλησιάζει goal
            old_dist = self._manhattan(self.state, self.goal)
            new_dist = self._manhattan(next_state, self.goal)

            step_cost = -1.0
            progress_reward = (old_dist - new_dist) * 0.5
            reward = step_cost + progress_reward

        done = False
        if next_state == self.goal:
            reward = +50.0
            done = True

        self.state = next_state
        return next_state, reward, done, {}

    def _manhattan(self, a, b):
        return abs(a[0] - b[0]) + abs(a[1] - b[1])


class QLearningAgent:
    """
    Q-learning agent για GridWorld.
    """

    def __init__(self, actions, alpha=0.1, gamma=0.99, epsilon=0.2):
        self.actions = list(actions)
        if not self.actions or len(set(self.actions)) != len(self.actions):
            raise ValueError("actions must be nonempty and unique")
        if not all(math.isfinite(v) and 0 <= v <= 1 for v in (alpha, gamma, epsilon)):
            raise ValueError("invalid Q-learning hyperparameters")
        self.q = defaultdict(lambda: np.zeros(len(self.actions), dtype=float))
        self._action_indices = {action: i for i, action in enumerate(self.actions)}
        self.alpha = alpha
        self.gamma = gamma
        self.epsilon = epsilon

    def _state_key(self, state):
        # μετατροπή (x, y) → string key
        return f"{state[0]}_{state[1]}"

    def select_action(self, state, *, explore=True):
        state_key = self._state_key(state)

        if explore and random.random() < self.epsilon:
            return random.choice(self.actions)
        else:
            return self.actions[int(np.argmax(self.q[state_key]))]

    def update(self, state, action, reward, next_state, done):
        state_key = self._state_key(state)
        next_state_key = self._state_key(next_state)

        best_next = 0.0
        if not done:
            best_next = np.max(self.q[next_state_key])

        action = self._action_indices[action]
        if not math.isfinite(reward):
            raise ValueError("reward must be finite")
        td_target = reward + self.gamma * best_next
        td_error = td_target - self.q[state_key][action]

        self.q[state_key][action] += self.alpha * td_error


def train_q_learning(
    episodes=2000,
    width=10,
    height=10,
    start=(0, 0),
    goal=(9, 9),
    obstacles=None,
):
    """
    Απλό training loop για Q-learning σε GridWorld.
    """
    env = GridWorldEnv(width, height, start, goal, obstacles)
    agent = QLearningAgent(actions=env.action_space)

    for ep in range(episodes):
        state = env.reset()
        total_reward = 0.0
        if state == env.goal:
            continue

        for _t in range(500):  # max steps per episode
            action = agent.select_action(state)
            next_state, reward, done, _ = env.step(action)
            agent.update(state, action, reward, next_state, done)

            state = next_state
            total_reward += reward

            if done:
                break

        # ελαφρύ decay της εpsilon για λιγότερο exploration
        if agent.epsilon > 0.01:
            agent.epsilon *= 0.999

        if (ep + 1) % 100 == 0:
            print(f"[RL] Episode {ep+1}/{episodes}, total_reward={total_reward:.2f}")

    return env, agent


def extract_policy_path(env: GridWorldEnv, agent: QLearningAgent, max_steps=200):
    """
    Χρησιμοποιεί το εκπαιδευμένο Q-table για να βρει path από start → goal.
    """
    state = env.reset()
    path = [state]
    if state == env.goal:
        return path

    for _ in range(max_steps):
        action = agent.select_action(state, explore=False)
        next_state, _, done, _ = env.step(action)
        path.append(next_state)
        state = next_state
        if done:
            break

    return path


# ============================================================
# 8) SAMPLING-BASED PLANNERS: PRM / RRT
# ============================================================

@dataclass
class ObstacleRect:
    """
    Ορθογώνιο εμπόδιο στον 2D χώρο.
    """
    x_min: float
    y_min: float
    x_max: float
    y_max: float

    def contains(self, x, y) -> bool:
        return (self.x_min <= x <= self.x_max) and (self.y_min <= y <= self.y_max)


def collision_free(x, y, obstacles):
    return all(not obs.contains(x, y) for obs in obstacles)


# -----------------------------
# PRM (Probabilistic Roadmap)
# -----------------------------

def segment_free(a, b, obstacles):
    """Reject segments intersecting closed axis-aligned rectangles."""
    for obs in obstacles:
        lo, hi = 0.0, 1.0
        for start, end, lower, upper in (
            (a[0], b[0], obs.x_min, obs.x_max),
            (a[1], b[1], obs.y_min, obs.y_max),
        ):
            delta = end - start
            if delta == 0:
                if not lower <= start <= upper:
                    lo, hi = 1.0, 0.0
                    break
            else:
                t1, t2 = (lower - start) / delta, (upper - start) / delta
                lo, hi = max(lo, min(t1, t2)), min(hi, max(t1, t2))
                if lo > hi:
                    break
        if lo <= hi:
            return False
    return True


def euclidean(a, b):
    return math.sqrt((a[0] - b[0])**2 + (a[1] - b[1])**2)


def prm_build_roadmap(
    n_samples,
    k_neighbors,
    obstacles,
    bounds=((0.0, 1.0), (0.0, 1.0))
):
    """
    Κατασκευή Probabilistic Roadmap (PRM) σε 2D.
    Επιστρέφει:
      nodes: λίστα σημείων (x, y)
      edges: adjacency list (λεξικό από node index -> λίστα (neighbor_idx, cost))
    """
    nodes = []
    edges = {}

    # 1) Δειγματοληψία σημείων
    for _ in range(max(0, 100 * n_samples)):
        if len(nodes) >= n_samples:
            break
        x = random.uniform(bounds[0][0], bounds[0][1])
        y = random.uniform(bounds[1][0], bounds[1][1])
        if collision_free(x, y, obstacles):
            nodes.append((x, y))

    # 2) Σύνδεση κάθε κόμβου με k πιο κοντινούς
    for i, p in enumerate(nodes):
        distances = [(j, euclidean(p, nodes[j])) for j in range(len(nodes)) if j != i]
        distances.sort(key=lambda tup: tup[1])
        neighbors = distances[:k_neighbors]

        edges[i] = []
        for j, dist in neighbors:
            # Εδώ θα έμπαινε line-collision check αν θέλαμε πιο αυστηρό PRM
            if segment_free(p, nodes[j], obstacles):
                edges[i].append((j, dist))

    return nodes, edges


def dijkstra(nodes, edges, start_idx, goal_idx):
    """
    Dijkstra πάνω σε roadmap για shortest path.
    """
    n = len(nodes)
    dist = [math.inf] * n
    prev = [-1] * n
    dist[start_idx] = 0.0

    visited = set()
    while len(visited) < n:
        current = None
        current_dist = math.inf
        for i in range(n):
            if i not in visited and dist[i] < current_dist:
                current = i
                current_dist = dist[i]

        if current is None:
            break
        if current == goal_idx:
            break

        visited.add(current)

        for neighbor, cost in edges.get(current, []):
            if neighbor in visited:
                continue
            alt = dist[current] + cost
            if alt < dist[neighbor]:
                dist[neighbor] = alt
                prev[neighbor] = current

    if not math.isfinite(dist[goal_idx]):
        return None

    # reconstruct path
    path_idx = []
    node = goal_idx
    while node != -1:
        path_idx.append(node)
        node = prev[node]
    path_idx.reverse()

    path = [nodes[i] for i in path_idx]
    return path


# -----------------------------
# RRT (Rapidly-exploring Random Tree)
# -----------------------------

@dataclass
class RRTNode:
    x: float
    y: float
    parent: int


class RRTPlanner:
    """
    Απλός RRT planner σε 2D.
    """

    def __init__(
        self,
        start,
        goal,
        obstacles,
        bounds=((0.0, 1.0), (0.0, 1.0)),
        step_size=0.05,
        goal_sample_rate=0.05,
        max_iters=5000,
        goal_tolerance=0.05
    ):
        self.start = start
        self.goal = goal
        self.obstacles = obstacles
        self.bounds = bounds
        self.step_size = step_size
        self.goal_sample_rate = goal_sample_rate
        self.max_iters = max_iters
        self.goal_tolerance = goal_tolerance

        self.nodes = [RRTNode(start[0], start[1], parent=-1)]

    def plan(self):
        for point in (self.start, self.goal):
            if not all(lo <= v <= hi for v, (lo, hi) in zip(point, self.bounds, strict=False)) or not collision_free(*point, self.obstacles):
                return None
        self.nodes = [RRTNode(*self.start, parent=-1)]
        if self.start == self.goal:
            return [self.start]
        for it in range(self.max_iters):
            # 1) δείγμα σημείου
            if random.random() < self.goal_sample_rate:
                x_rand, y_rand = self.goal
            else:
                x_rand = random.uniform(self.bounds[0][0], self.bounds[0][1])
                y_rand = random.uniform(self.bounds[1][0], self.bounds[1][1])

            # 2) εύρεση κοντινότερου κόμβου
            nearest_idx = self._nearest_node_index(x_rand, y_rand)
            x_near, y_near = self.nodes[nearest_idx].x, self.nodes[nearest_idx].y

            # 3) κίνηση από near προς rand
            x_new, y_new = self._steer(x_near, y_near, x_rand, y_rand)

            # 4) collision check
            if not segment_free((x_near, y_near), (x_new, y_new), self.obstacles):
                continue

            # 5) πρόσθεση νέου κόμβου στο δέντρο
            new_node = RRTNode(x_new, y_new, parent=nearest_idx)
            self.nodes.append(new_node)

            # 6) έλεγχος αν φτάσαμε κοντά στο goal
            if euclidean((x_new, y_new), self.goal) <= self.goal_tolerance and segment_free((x_new, y_new), self.goal, self.obstacles):
                print(f"[RRT] Goal reached at iteration {it}")
                path = self._reconstruct_path(len(self.nodes) - 1)
                if path[-1] != self.goal:
                    path.append(self.goal)
                return path

        print("[RRT] Goal NOT reached within iteration limit")
        return None

    def _nearest_node_index(self, x, y):
        dists = [
            (i, (node.x - x)**2 + (node.y - y)**2) for i, node in enumerate(self.nodes)
        ]
        dists.sort(key=lambda tup: tup[1])
        return dists[0][0]

    def _steer(self, x_from, y_from, x_to, y_to):
        dx = x_to - x_from
        dy = y_to - y_from
        dist = math.sqrt(dx**2 + dy**2)
        if dist < 1e-6:
            return x_from, y_from
        scale = min(1.0, self.step_size / dist)
        x_new = x_from + dx * scale
        y_new = y_from + dy * scale
        # clip στα bounds
        x_new = min(max(x_new, self.bounds[0][0]), self.bounds[0][1])
        y_new = min(max(y_new, self.bounds[1][0]), self.bounds[1][1])
        return x_new, y_new

    def _reconstruct_path(self, node_idx):
        path = []
        while node_idx != -1:
            node = self.nodes[node_idx]
            path.append((node.x, node.y))
            node_idx = node.parent
        path.reverse()
        return path


# ============================================================
# 9) RL MODEL COMPARISON / EVALUATION
# ============================================================

@dataclass
class RLModelConfig:
    name: str
    episodes: int
    obstacles: set | None  # set of (x, y) grid cells with obstacles


def train_rl_model(config: RLModelConfig, grid_size: int = 10):
    """
    Εκπαιδεύει ένα RL μοντέλο (Q-learning) για συγκεκριμένη διαμόρφωση εμποδίων.
    Επιστρέφει (env, agent).
    """
    env, agent = train_q_learning(
        episodes=config.episodes,
        width=grid_size,
        height=grid_size,
        start=(0, 0),
        goal=(grid_size - 1, grid_size - 1),
        obstacles=config.obstacles,
    )
    return env, agent


def evaluate_agent(env: GridWorldEnv, agent: QLearningAgent,
                   n_episodes: int = 100, max_steps: int = 200, *, explore: bool = False):
    """
    Αξιολόγηση ενός εκπαιδευμένου agent σε πολλά επεισόδια.

    Μετράμε:
      - success_rate
      - mean_steps_successful
      - mean_return
    """
    successes = 0
    returns = []
    steps_success = []

    for _ep in range(n_episodes):
        state = env.reset()
        total_reward = 0.0
        done = False
        if state == env.goal:
            successes += 1
            steps_success.append(0)
            returns.append(0.0)
            continue

        for t in range(max_steps):
            action = agent.select_action(state, explore=explore)
            next_state, reward, done, _ = env.step(action)
            total_reward += reward
            state = next_state
            if done:
                if state == env.goal:
                    successes += 1
                    steps_success.append(t + 1)
                break

        returns.append(total_reward)

    success_rate = successes / n_episodes if n_episodes > 0 else 0.0
    mean_return = float(np.mean(returns)) if returns else 0.0
    mean_steps_successful = (
        float(np.mean(steps_success)) if steps_success else float("inf")
    )

    return {
        "success_rate": success_rate,
        "mean_return": mean_return,
        "mean_steps_successful": mean_steps_successful,
        "episodes": n_episodes,
    }


def compare_rl_models():
    """
    Συγκρίνει πολλαπλά RL μοντέλα (διαφορετικά εμπόδια / training episodes)
    και τυπώνει πίνακα με μετρικές.
    """
    grid_size = 10

    # Ορισμός μοντέλων
    configs = [
        RLModelConfig(
            name="no_obstacles",
            episodes=500,
            obstacles=None,
        ),
        RLModelConfig(
            name="center_wall",
            episodes=500,
            obstacles={(3, 3), (3, 4), (3, 5), (4, 5), (5, 5)},
        ),
        RLModelConfig(
            name="diagonal_barrier",
            episodes=700,
            obstacles={(i, i) for i in range(3, 7)},
        ),
    ]

    results = []

    print("=== RL MODEL COMPARISON (GridWorld) ===")
    print(f"Grid size: {grid_size}x{grid_size}")
    print(f"{'model':20s}  {'succ_rate':>9s}  {'mean_steps_succ':>15s}  {'mean_return':>12s}")

    for cfg in configs:
        print(f"\n[INFO] Training model '{cfg.name}' for {cfg.episodes} episodes...")
        env, agent = train_rl_model(cfg, grid_size=grid_size)
        metrics = evaluate_agent(env, agent, n_episodes=100, max_steps=grid_size * grid_size)
        results.append((cfg, metrics))

        print(f"     -> success_rate       = {metrics['success_rate']:.3f}")
        print(f"     -> mean_steps_success = {metrics['mean_steps_successful']:.2f}")
        print(f"     -> mean_return        = {metrics['mean_return']:.2f}")

    print("\n=== SUMMARY TABLE ===")
    print(f"{'model':20s}  {'succ_rate':>9s}  {'mean_steps_succ':>15s}  {'mean_return':>12s}")
    for cfg, m in results:
        print(
            f"{cfg.name:20s}  "
            f"{m['success_rate']:9.3f}  "
            f"{m['mean_steps_successful']:15.2f}  "
            f"{m['mean_return']:12.2f}"
        )


# ============================================================
# MAIN ENTRY POINT: RUN RL MODEL COMPARISON
# ============================================================

if __name__ == "__main__":
    compare_rl_models()
