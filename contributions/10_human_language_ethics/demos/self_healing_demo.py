import sys
from pathlib import Path

# Shared modules live in sibling folders; declare them so the script runs from any directory.
_REPO_ROOT = Path(__file__).resolve().parents[3]
for _folder in (
    "core",
):
    sys.path.append(str(_REPO_ROOT / _folder))

from self_healing_policy import SelfHealingConfig, SelfHealingPolicy


def main():
    config = SelfHealingConfig(
        drift_threshold=0.6,
        calibration_threshold=0.5,
        regret_threshold=0.5,
        failure_threshold=0.3,
        cooldown_steps=3,
    )
    policy = SelfHealingPolicy(config=config)

    # Synthetic time-series of metrics per step
    # (step, drift, calib_error, regret, failure_rate)
    trajectory = [
        (0, 0.2, 0.1, 0.1, 0.0),
        (1, 0.4, 0.2, 0.2, 0.1),
        (2, 0.65, 0.3, 0.2, 0.1),  # high drift
        (3, 0.7, 0.6, 0.3, 0.25),  # drift + calib
        (4, 0.5, 0.7, 0.6, 0.35),  # calib + regret + failures
        (7, 0.3, 0.4, 0.7, 0.4),   # mostly regret + failures
        (10, 0.7, 0.2, 0.2, 0.0),  # drift again
    ]

    print("=== Self-Healing Navigation Demo ===")
    for step, drift, calib, regret, fail_rate in trajectory:
        decision = policy.evaluate(
            step=step,
            metrics={
                "drift": drift,
                "calibration_error": calib,
                "heuristic_regret": regret,
                "failure_rate": fail_rate,
            },
        )

        print(f"\nStep {step}:")
        print(f"  drift        = {drift:.2f}")
        print(f"  calib_error  = {calib:.2f}")
        print(f"  regret       = {regret:.2f}")
        print(f"  failure_rate = {fail_rate:.2f}")
        if decision.trigger:
            print("  SELF_HEALING_TRIGGER = True")
            print("  reasons:")
            for r in decision.reasons:
                print(f"    - {r}")
            print("  recommended_actions:")
            for a in decision.recommended_actions:
                print(f"    - {a}")
            print('  -> π.χ. "Επανεκπαιδεύω heuristic με νέο dataset και '
                  'ξανατρέχω calibration για uncertainty grids."')
        else:
            print("  SELF_HEALING_TRIGGER = False")


if __name__ == "__main__":
    main()
