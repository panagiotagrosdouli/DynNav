"""Curriculum versus target-only PPO when only arrival is rewarded (C22).

``compare_shaped_ppo.py`` pays for every step towards the goal, so the hardest
stage can be learned directly and a curriculum has nothing to add. Here the
agent is paid only when it arrives. Everything else is the same.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare_shaped_ppo as shaped  # noqa: E402

evaluate = shaped.evaluate


class SparseCurriculumEnv(shaped.CurriculumNavEnv):
    """A small cost per step and one payment on arrival."""

    def step(self, action):
        obs, _, done, info = super().step(action)
        return obs, -0.01 + 5.0 * info["success"], done, info


def train(strategy: str, seed: int, updates: int):
    return shaped.train(strategy, seed, updates, environment=SparseCurriculumEnv)
