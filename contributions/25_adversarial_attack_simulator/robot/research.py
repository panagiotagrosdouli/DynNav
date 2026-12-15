"""C25 passive LiDAR health audit and declared offline availability fixtures."""
from dataclasses import dataclass
from pathlib import Path
import math
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[2]/"scripts/dedicated_robot"))
from local_research_inputs import run, scan_arrays

RECOVERY_SAMPLES = 3


@dataclass
class HealthGate:
    """Fail closed for data use, never an authorization to move."""
    recovery_samples: int = RECOVERY_SAMPLES
    last_stamp: int = 0
    streak: int = 0
    latched: bool = True

    def __post_init__(self):
        if self.recovery_samples < 1:
            raise ValueError("positive recovery sample count required")

    def update(self, row, reference):
        reason = "healthy"
        stamp = None
        if row is None:
            reason = "missing_observation"
        else:
            try:
                stamp = int(row["stamp_ns"])
                geometry = np.array([row[k] for k in ("angle_min","angle_increment","range_min","range_max")],float)
                values = np.asarray(row["ranges"],float)
                if stamp <= self.last_stamp or stamp <= 0:
                    reason = "nonincreasing_timestamp"
                elif (values.shape != (1080,) or not np.isfinite(geometry).all()
                      or not np.allclose(geometry,reference,atol=1e-6,rtol=0)
                      or geometry[1] <= 0 or not 0 <= geometry[2] < geometry[3]):
                    reason = "invalid_geometry"
                elif (np.isnan(values).any() or np.isneginf(values).any()
                      or np.any(np.isfinite(values)&((values<geometry[2])|(values>geometry[3])))
                      or not np.any(np.isfinite(values)&(values>=geometry[2])&(values<=geometry[3]))):
                    reason = "invalid_returns"
            except (KeyError,TypeError,ValueError,OverflowError):
                reason = "malformed_observation"
        if reason == "healthy":
            self.last_stamp = stamp
            self.streak = min(self.streak+1,self.recovery_samples)
            self.latched = self.streak < self.recovery_samples
        else:
            self.streak = 0
            self.latched = True
        return dict(stamp_ns=stamp,health=reason,consecutive_healthy=self.streak,
                    data_usable=not self.latched,motion_authorized=False)


def replay(items, reference, recovery_samples):
    gate=HealthGate(recovery_samples)
    trace=[]
    for index,(row,label) in enumerate(items):
        trace.append(dict(index=index,declared_label=label,**gate.update(row,reference)))
    return trace


def fixture_summary(trace):
    faults=[i for i,row in enumerate(trace) if row["declared_label"]!="measured_copy"]
    if len(faults)!=1:
        raise ValueError("one declared fixture required")
    fault=faults[0]
    recovered=next((i-fault for i in range(fault+1,len(trace)) if trace[i]["data_usable"]),None)
    return dict(fixture_blocked=not trace[fault]["data_usable"],
                recovery_delay_observations=recovered,
                healthy_observations_held_after_fault=sum(
                    not row["data_usable"] and row["health"]=="healthy" for row in trace[fault+1:]),
                motion_authorized=False)


def evaluate(rows, clearance):
    ranges,valid=scan_arrays(rows)
    if len(rows)!=12 or not math.isfinite(clearance) or clearance<=0:
        raise ValueError("expected 12 observations and positive clearance")
    reference=np.array([rows[0][k] for k in ("angle_min","angle_increment","range_min","range_max")],float)
    measured=replay([(row,"measured_unlabeled") for row in rows],reference,RECOVERY_SAMPLES)
    # Fixtures are local missing inputs and an already consumed observation,
    # never published or written into a sensor/controller message channel.
    prefix=[(row,"measured_copy") for row in rows[:5]]
    suffix=[(row,"measured_copy") for row in rows[5:]]
    cases={}
    for name,row in (("missing_observation",None),("stale_observation",rows[4])):
        items=prefix+[(row,name)]+suffix
        guarded=replay(items,reference,RECOVERY_SAMPLES)
        immediate=replay(items,reference,1)
        cases[name]=dict(guarded=fixture_summary(guarded),immediate=fixture_summary(immediate),
                         guarded_trace=guarded,immediate_trace=immediate)
    # A fixture contract is evaluated only if measured copies actually meet the
    # declared health checks; do not silently relabel unexpected observations.
    clean_health=all(row["health"]=="healthy" for row in measured)
    checks=dict(measured_reference_healthy_under_declared_rules=clean_health,
                faults_blocked=all(c[a]["fixture_blocked"] for c in cases.values() for a in ("guarded","immediate")),
                guarded_three_observation_recovery=all(c["guarded"]["recovery_delay_observations"]==3 for c in cases.values()),
                immediate_one_observation_recovery=all(c["immediate"]["recovery_delay_observations"]==1 for c in cases.values()))
    return dict(passed=all(checks.values()),checks=checks,recovery_samples=RECOVERY_SAMPLES,
                measured_observations=len(rows),measured_labels="unlabeled simulation observations",
                measured_trace=measured,measured_valid_return_counts=valid.sum(axis=1).tolist(),
                measured_nearest_return_m=float(ranges[valid].min()),
                declared_fixture_count=len(cases),fixtures=cases,
                actual_faults_established=0,actual_faults_injected=0,
                actuation_commanded=False,physical_robot_trials=0,
                scope="Passive live simulated scan audit plus in-memory availability fixtures; data-use gate only, no genuine attack/fault labels, sensor or network modification, enforced stop, physical recovery or attack detection efficacy.")


if __name__=="__main__":
    raise SystemExit(run("C25","scan",evaluate))
