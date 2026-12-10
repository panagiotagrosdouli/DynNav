#!/usr/bin/env python3
"""Matched-step CPU PPO comparison: adaptive curriculum vs fixed target difficulty.

The conventional baseline trains directly at the hardest registered stage.
Both conditions use the same PPO initialization, training seed, exact environment
step budget, and independent held-out extreme-stage evaluation seeds. This is a
small synthetic benchmark, not evidence of robot performance.
"""
from __future__ import annotations

import argparse
import csv
from dataclasses import asdict, replace
import hashlib
import json
from pathlib import Path
import platform
import subprocess
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
PPO_ROOT = ROOT.parent / "21_ppo_navigation_agent"
if str(PPO_ROOT) not in sys.path:
    sys.path.insert(0, str(PPO_ROOT))

from curriculum_rl import (  # noqa: E402
    CURRICULUM_STAGES,
    CurriculumNavEnv,
    CurriculumScheduler,
    CurriculumStrategy,
)
from ppo_nav_agent import PPOAgent, PPOConfig  # noqa: E402


def _train_one(strategy: str, seed: int, step_budget: int, output: Path) -> tuple[list[dict], PPOAgent, dict]:
    if strategy == "adaptive":
        scheduler = CurriculumScheduler(
            strategy=CurriculumStrategy.ADAPTIVE,
            window_size=25,
        )
    elif strategy == "fixed_target":
        target = replace(CURRICULUM_STAGES[-1], name="extreme_fixed")
        scheduler = CurriculumScheduler(
            stages=[target],
            strategy=CurriculumStrategy.FIXED,
            advance_every=step_budget + 1,
            window_size=25,
        )
    else:
        raise ValueError(f"unsupported strategy: {strategy}")

    config = PPOConfig(obs_dim=6, action_dim=2, hidden_dim=32, batch_size=64)
    env = CurriculumNavEnv(scheduler, obs_dim=config.obs_dim, seed=seed)
    agent = PPOAgent(config)
    agent._rng = np.random.default_rng(seed)
    rows: list[dict] = []
    used_steps = 0
    episode = 0

    while used_steps < step_budget:
        episode += 1
        obs = env.reset()
        start_stage = scheduler.current.name
        start_stage_idx = scheduler.current_stage_idx
        agent.buffer.clear()
        ep_reward = 0.0
        ep_steps = 0
        done = False
        info: dict = {}

        while not done and used_steps < step_budget:
            action, log_prob, value = agent.select_action(obs)
            next_obs, reward, done, info = env.step(action)
            terminal = bool(info.get("success", False))
            agent.buffer.add(obs, action, log_prob, reward, value, float(terminal))
            obs = next_obs
            ep_reward += float(reward)
            ep_steps += 1
            used_steps += 1

        if not agent.buffer.obs:
            raise RuntimeError("training budget ended without a PPO rollout")
        last_value = 0.0 if info.get("success", False) else agent.critic.forward(obs)
        advantages, returns = agent.buffer.compute_gae(
            last_value, config.gamma, config.gae_lambda
        )
        losses = agent.update(advantages, returns)
        rows.append({
            "strategy": strategy,
            "seed": seed,
            "episode": episode,
            "env_steps": used_steps,
            "episode_steps": ep_steps,
            "stage": start_stage,
            "stage_idx": start_stage_idx,
            "success": int(bool(info.get("success", False))) if done else "",
            "episode_complete": int(done),
            "episode_return": round(ep_reward, 6),
            "policy_loss": losses["policy_loss"],
            "value_loss": losses["value_loss"],
            "entropy": losses["entropy"],
            "total_loss": losses["total_loss"],
        })

    output.mkdir(parents=True, exist_ok=True)
    weights = {"actor_log_std": agent.actor.log_std}
    for family, network in (("actor", agent.actor), ("critic", agent.critic)):
        for layer_name in ("l1", "l2", "out"):
            layer = getattr(network, layer_name)
            weights[f"{family}_{layer_name}_W"] = layer.W
            weights[f"{family}_{layer_name}_b"] = layer.b
    checkpoint = output / f"{strategy}_seed_{seed}.npz"
    np.savez(checkpoint, **weights)

    train_path = output / f"{strategy}_seed_{seed}_training.csv"
    with train_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    metadata = {
        "strategy": strategy,
        "training_seed": seed,
        "environment_steps": used_steps,
        "requested_step_budget": step_budget,
        "episodes_started": episode,
        "completed_episodes": sum(row["episode_complete"] for row in rows),
        "final_stage": scheduler.current.name,
        "stage_transitions": scheduler.summary()["stage_transitions"],
        "checkpoint": checkpoint.name,
        "checkpoint_sha256": hashlib.sha256(checkpoint.read_bytes()).hexdigest(),
        "training_log": train_path.name,
        "training_log_sha256": hashlib.sha256(train_path.read_bytes()).hexdigest(),
    }
    return rows, agent, metadata


def _evaluate(agent: PPOAgent, strategy: str, training_seed: int, seeds: list[int]) -> list[dict]:
    target = replace(CURRICULUM_STAGES[-1], name="heldout_extreme")
    scheduler = CurriculumScheduler(stages=[target], strategy=CurriculumStrategy.FIXED)
    records = []
    for eval_seed in seeds:
        env = CurriculumNavEnv(scheduler, obs_dim=agent.cfg.obs_dim, seed=eval_seed)
        obs = env.reset()
        total_reward = 0.0
        done = False
        info: dict = {}
        steps = 0
        while not done:
            action = agent.actor.forward(obs)[0]
            obs, reward, done, info = env.step(action)
            total_reward += float(reward)
            steps += 1
        records.append({
            "strategy": strategy,
            "training_seed": training_seed,
            "evaluation_seed": eval_seed,
            "success": int(bool(info.get("success", False))),
            "steps": steps,
            "return": round(total_reward, 6),
            "final_goal_distance": round(float(info["dist_goal"]), 6),
            "evaluation_stage": target.name,
        })
    return records


def run_comparison(step_budget: int, training_seeds: list[int], eval_seeds: list[int], output: Path) -> dict:
    if step_budget < 1 or not training_seeds or len(eval_seeds) < 2:
        raise ValueError("step budget must be positive; require training seeds and at least two evaluation seeds")
    if len(set(training_seeds)) != len(training_seeds) or len(set(eval_seeds)) != len(eval_seeds):
        raise ValueError("training and evaluation seeds must each be unique")
    if set(training_seeds) & set(eval_seeds):
        raise ValueError("training and held-out evaluation seeds must be disjoint")
    output.mkdir(parents=True, exist_ok=True)
    all_training: list[dict] = []
    all_evaluation: list[dict] = []
    run_metadata = []

    for seed in training_seeds:
        for strategy in ("adaptive", "fixed_target"):
            training_rows, agent, metadata = _train_one(strategy, seed, step_budget, output)
            all_training.extend(training_rows)
            evaluation = _evaluate(agent, strategy, seed, eval_seeds)
            all_evaluation.extend(evaluation)
            metadata["evaluation_seeds"] = eval_seeds
            metadata["evaluation_successes"] = sum(row["success"] for row in evaluation)
            metadata["evaluation_trials"] = len(evaluation)
            metadata["evaluation_mean_return"] = float(np.mean([row["return"] for row in evaluation]))
            metadata["evaluation_mean_steps"] = float(np.mean([row["steps"] for row in evaluation]))
            run_metadata.append(metadata)

    for name, rows in (("training.csv", all_training), ("heldout.csv", all_evaluation)):
        with (output / name).open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)

    summary = {
        "evidence": "actual_cpu_ppo_matched_environment_step_budget_synthetic",
        "environment": "CurriculumNavEnv; evaluation fixed at the hardest registered synthetic stage",
        "baseline": "fixed_target trains at the hardest registered stage from the first step",
        "step_budget_per_training_seed_and_strategy": step_budget,
        "training_seeds": training_seeds,
        "evaluation_seeds": eval_seeds,
        "optimizer": "CPU PyTorch autograd; clipped Gaussian PPO surrogate; SGD; gradient clipping",
        "configuration": asdict(PPOConfig(obs_dim=6, action_dim=2, hidden_dim=32, batch_size=64)),
        "source_revision": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "trainer_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "curriculum_source_sha256": hashlib.sha256((ROOT / "curriculum_rl.py").read_bytes()).hexdigest(),
        "ppo_source_sha256": hashlib.sha256((PPO_ROOT / "ppo_nav_agent.py").read_bytes()).hexdigest(),
        "platform": platform.platform(),
        "runs": run_metadata,
        "limitations": [
            "Synthetic 2D point-navigation environment; no ROS, Gazebo, or physical robot.",
            "Small training budgets and seed count are exploratory, not confirmatory.",
            "Held-out evaluation is independent by environment seed but uses the same environment generator and target stage.",
            "No curriculum advantage is presumed; retain per-seed outcomes and negative results.",
        ],
    }
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--step-budget", type=int, default=4096)
    parser.add_argument("--training-seeds", type=int, nargs="+", default=[41, 42, 43])
    parser.add_argument("--eval-seeds", type=int, nargs="+", default=list(range(1000, 1016)))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = run_comparison(args.step_budget, args.training_seeds, args.eval_seeds, args.output)
    for row in result["runs"]:
        print(
            f"{row['strategy']} seed={row['training_seed']} "
            f"steps={row['environment_steps']} final_stage={row['final_stage']} "
            f"eval_success={row['evaluation_successes']}/{row['evaluation_trials']} "
            f"eval_return={row['evaluation_mean_return']:.3f}"
        )


if __name__ == "__main__":
    main()
