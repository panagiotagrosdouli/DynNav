"""Synthetic demonstration of human-weighted PRM on an explicit toy risk field.

No recorded robot measurements, language-model inference or hardware safety
validation are implied by this example.
"""
from importlib import import_module

import numpy as np

from modules.graph_planning.prm_planner import PRMPlanner

HumanAwarePlannerWrapper = import_module(
    "contributions.10_human_language_ethics.code.human_aware_real_planner"
).HumanAwarePlannerWrapper


def build_base_planner():
    def edge_risk(a, b):
        midpoint = (np.asarray(a) + np.asarray(b)) / 2
        return float(np.linalg.norm(a-b) * np.exp(-((midpoint[0]-2.5)**2+(midpoint[1]-2.5)**2)))
    return PRMPlanner(seed=7, assume_free_space=True, edge_risk=edge_risk)


def main():
    planner = build_base_planner()
    wrapper = HumanAwarePlannerWrapper(planner, "Prefer a safer route", 1.0)
    route, weight = wrapper.plan_with_human_lambda(1.0, start=(0.,0.), goal=(5.,5.))
    print("Synthetic PRM with explicit toy risk field")
    print("Effective risk weight:", weight)
    print("Route found:", route is not None)
    if route is None:
        raise RuntimeError("no route in the sampled roadmap")
    print("Waypoints:", len(route))


if __name__ == "__main__":
    main()
