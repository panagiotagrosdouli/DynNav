# Historical core prototypes

This folder is retained for research history; the canonical package is [dynnav](../dynnav/). Do not interpret these prototypes as certified robot safety or evidence of physical efficacy.

This repair covers risk-weighted search (exact max-risk objective by threshold enumeration, potentially expensive on large maps), EKF angular innovations and covariance, the linear security-adaptive fusion prototype historically named UKF, offline lambda-sweep replay, endpoint validation, bounded planner scales, small synthetic worlds and conservative shortcut smoothing. The offline sweep is a replay of a fixed CSV, not independent episodes or live planning. The default shortcut smoother preserves the path unless a collision-check callback or explicit free-space assumption is supplied.

Run targeted regression tests from the checkout root:

```bash
python -m pytest tests/test_legacy_core_integrity.py -q
```

Other legacy prototypes need separate dependency, algorithm and runtime verification, notably the sampling planners, NBV implementations, online model training and full navigation supervisor. No retained results or dataset files were rewritten.
