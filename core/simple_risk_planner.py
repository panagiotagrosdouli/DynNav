"""
simple_risk_planner.py

Απλός risk-aware planner demo ΧΩΡΙΣ ανθρώπινη προτίμηση.

- Έχουμε υποθετικά 3 paths.
- Κάθε path έχει (length, risk).
- Χρησιμοποιούμε:
      cost = length + lambda_robot * risk
- Επιλέγουμε το path με το μικρότερο cost.
"""


import math


class SimpleRiskPlanner:
    def __init__(self, lambda_robot: float = 1.0):
        if not math.isfinite(lambda_robot) or lambda_robot < 0:
            raise ValueError("lambda_robot must be finite and nonnegative")
        self.lambda_robot = lambda_robot

    def evaluate_path_cost(self, path_length: float, path_risk: float) -> float:
        """
        Βασικό cost:
            cost = length + λ * risk
        """
        if not math.isfinite(path_length) or path_length < 0:
            raise ValueError("path_length must be finite and nonnegative")
        if not math.isfinite(path_risk) or path_risk < 0:
            raise ValueError("path_risk must be finite and nonnegative")
        cost = path_length + self.lambda_robot * path_risk
        if not math.isfinite(cost):
            raise ValueError("path cost must be finite")
        return cost

    def select_best_path(self, candidates):
        """
        candidates: λίστα από dicts με keys:
            - 'name'
            - 'length'
            - 'risk'
        """
        best = None
        best_cost = float("inf")

        for c in candidates:
            cost = self.evaluate_path_cost(c["length"], c["risk"])
            if cost < best_cost:
                best_cost = cost
                best = (c, cost)

        return best


def main():
    # Υποθετικά 3 paths
    candidates = [
        {"name": "A", "length": 10.0, "risk": 0.2},
        {"name": "B", "length": 8.0, "risk": 0.6},
        {"name": "C", "length": 12.0, "risk": 0.1},
    ]

    lambda_robot = 1.0  # baseline risk weight
    planner = SimpleRiskPlanner(lambda_robot=lambda_robot)

    print("=== Baseline risk-aware planner (NO human preference) ===")
    print(f"lambda_robot = {lambda_robot}\n")

    for c in candidates:
        cost = planner.evaluate_path_cost(c["length"], c["risk"])
        print(
            f"Path {c['name']}: length={c['length']}, "
            f"risk={c['risk']}, cost={cost:.3f}"
        )

    best, best_cost = planner.select_best_path(candidates)
    print("\nBest path:", best["name"], "with cost:", best_cost)


if __name__ == "__main__":
    main()
