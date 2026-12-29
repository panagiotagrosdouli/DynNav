"""Deterministic software comparison; synthetic map and receipt times only."""
import json
from importlib import import_module

import numpy as np

c04 = import_module("contributions.04_irreversibility_returnability.code.returnability_map")
c05 = import_module("contributions.05_safe_mode_navigation.code.safe_mode_controller")
gate = import_module("contributions.05_safe_mode_navigation.code.returnability_gate")
paired = import_module("contributions.05_safe_mode_navigation.code.paired_supervisor")


def run():
    cfg = c04.ReturnabilityConfig()
    scores = np.zeros((1, 5))
    free = np.ones((1, 5), dtype=bool)
    old = c05.SafeModeController()
    old.update(None)
    new = paired.PairedSupervisor(c05.SafeModeController(), max_age=2)
    rows = []

    def tick(label, stamp, now, cost):
        _, a = gate.supervise(old, 0.1, cost, cfg.unreachable_cost,
                              now=now, risk_time=stamp, return_time=stamp, max_age=2)
        b = new.observe(0.1, cost, cfg.unreachable_cost,
                        now=now, risk_time=stamp, return_time=stamp)
        rows.append(dict(label=label, stamp=stamp, now=now, return_cost=float(cost),
                         stateless=a.state.value, paired=b.output.state.value,
                         paired_consumed=b.consumed_pair))

    free[0, 2] = False
    tick("closure", 1, 1, c04.compute_return_cost_grid(free, scores, (0, 0), cfg)[0, 4])
    free[0, 2] = True
    cost = c04.compute_return_cost_grid(free, scores, (0, 0), cfg)[0, 4]
    tick("reopen", 2, 2, cost)
    for _ in range(100):
        tick("duplicate", 2, 2.5, cost)
    for stamp in range(3, 8):
        tick("new_pair", stamp, stamp, cost)
    duplicates = [r for r in rows if r["label"] == "duplicate"]
    return {"scope": "synthetic software comparison; not physical safety evidence",
            "duplicate_count": len(duplicates),
            "stateless_nonstop_duplicates": sum(r["stateless"] != "EMERGENCY_STOP" for r in duplicates),
            "paired_nonstop_duplicates": sum(r["paired"] != "EMERGENCY_STOP" for r in duplicates),
            "paired_consumed_duplicates": sum(r["paired_consumed"] for r in duplicates),
            "rows": rows}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, allow_nan=False))
