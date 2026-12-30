"""Train the C21 PPO policy to convergence and evaluate it on held-out episodes.

Synthetic point-robot environment only. Several training seeds are trained and
all of them are reported; episodes are paired across policies by seed.

    python contributions/21_ppo_navigation_agent/experiments/train_ppo_policy.py --out-dir results/c21_ppo
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from dataclasses import asdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ppo_nav_agent import NavEnv, PPOAgent, PPOConfig  # noqa: E402
from ppo_policy_evaluator import greedy_goal_action, shield_action  # noqa: E402

EVALUATION_SEED = 1_000_000  # never used for training
LAYERS = ("l1", "l2", "out")


def training_config() -> PPOConfig:
    return PPOConfig(obs_dim=13, hidden_dim=64, rollout_len=2048, batch_size=128, n_epochs=8, gamma=0.98,
                     lr_actor=3e-4, lr_critic=1e-3, entropy_coef=0.001, lambda_risk=0.1, progress_reward=1.0,
                     terminate_on_collision=True, optimizer="adam")


def save_actor(path: Path, agent: PPOAgent) -> None:
    arrays = {f"{n}_{k}": getattr(getattr(agent.actor, n), k).astype(np.float32) for n in LAYERS for k in ("W", "b")}
    np.savez_compressed(path, obs_dim=agent.cfg.obs_dim, **arrays)


def load_actor(path: Path):
    """Return a deterministic obs -> action function from a saved actor."""
    data = np.load(path)

    def act(obs: np.ndarray) -> np.ndarray:
        x = np.asarray(obs, dtype=float)[: int(data["obs_dim"])]
        for name in LAYERS:
            x = np.tanh(x @ data[f"{name}_W"] + data[f"{name}_b"])
        return x

    return act


def evaluate(action_fn, episodes: int, shielded: bool = False, max_steps: int = 200) -> list[dict]:
    rows = []
    for episode in range(episodes):
        env = NavEnv(training_config(), seed=EVALUATION_SEED + episode)
        env.max_steps = max_steps
        obs = env.reset()
        clearance, done, info = np.inf, False, {}
        while not done:
            action = action_fn(obs, env)
            if shielded:
                action, _ = shield_action(action, env)
            obs, _, done, info = env.step(action)
            clearance = min(clearance, float(info["min_obs_dist"]))
        rows.append({"episode": episode, "collision": clearance < 0.4,
                     "success": bool(info["dist_goal"] < 0.5 and clearance >= 0.4),
                     "steps": env.steps, "min_clearance": clearance})
    return rows


def summarise(rows: list[dict]) -> dict:
    n = len(rows)
    p = sum(r["success"] for r in rows) / n
    return {"episodes": n, "success_rate": p, "success_standard_error": float(np.sqrt(p * (1 - p) / n)),
            "collision_rate": sum(r["collision"] for r in rows) / n,
            "timeout_rate": sum(not r["success"] and not r["collision"] for r in rows) / n,
            "mean_steps": float(np.mean([r["steps"] for r in rows])),
            "mean_min_clearance": float(np.mean([r["min_clearance"] for r in rows]))}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--updates", type=int, default=150)
    parser.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2])
    parser.add_argument("--episodes", type=int, default=500)
    args = parser.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)

    greedy = lambda obs, env: greedy_goal_action(env, speed=1.0)  # noqa: E731
    table = {"greedy": summarise(evaluate(greedy, args.episodes)),
             "greedy_shielded": summarise(evaluate(greedy, args.episodes, shielded=True))}
    curve = []
    for seed in args.seeds:
        config = training_config()
        agent = PPOAgent(config)
        for index, layer in enumerate(getattr(net, n) for net in (agent.actor, agent.critic) for n in LAYERS):
            layer.W = np.random.default_rng([seed, index]).standard_normal(layer.W.shape) / np.sqrt(layer.W.shape[0])
        agent.actor.out.W *= 0.01  # start close to zero mean action
        agent._rng = np.random.default_rng(seed)
        if seed == args.seeds[0]:
            table["ppo_untrained"] = summarise(evaluate(lambda o, e, a=agent: a.actor.forward(o)[0], args.episodes))
        start = time.monotonic()
        for record in agent.train(NavEnv(config, seed=seed), n_updates=args.updates):
            curve.append({"seed": seed, "update": record["update"], "env_steps": record["update"] * config.rollout_len,
                          "mean_ep_reward": record["mean_ep_reward"], "mean_ep_length": record["mean_ep_length"]})
        path = args.out_dir / f"ppo_actor_seed{seed}.npz"
        save_actor(path, agent)
        actor = load_actor(path)
        table[f"ppo_seed{seed}"] = summarise(evaluate(lambda o, e, a=actor: a(o), args.episodes))
        table[f"ppo_seed{seed}_shielded"] = summarise(evaluate(lambda o, e, a=actor: a(o), args.episodes, shielded=True))
        print(f"seed {seed}: {time.monotonic() - start:.0f}s {table[f'ppo_seed{seed}']}", flush=True)

    with (args.out_dir / "training_curve.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(curve[0]))
        writer.writeheader()
        writer.writerows(curve)
    report = {"evidence_level": "synthetic point-robot environment", "physical_robot_trials": 0,
              "training_seeds": args.seeds, "updates": args.updates, "evaluation_first_seed": EVALUATION_SEED,
              "configuration": asdict(training_config()), "policies": table}
    (args.out_dir / "summary.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    for name, row in table.items():
        print(f"{name:<22} success={row['success_rate']:.3f} collision={row['collision_rate']:.3f} "
              f"timeout={row['timeout_rate']:.3f} steps={row['mean_steps']:.1f}")


if __name__ == "__main__":
    main()
