# C16 — Frozen cross-session FedAvg protocol (2026-12-10)

Status: new implementation and seven local fixture tests passed. Real four-session replay is **not executed**: local DNS failed on the official source. Full CI is pending. No new empirical real-data RMSE is claimed.

## Design

Source: Trekel et al., IROS 2025, [LILocBench](https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/), CC BY-NC-SA; reduced ROS1 bags for noncommercial research only. Three complete recorded sessions (static_0, dynamics_0, lt_changes_0) form three offline pseudo-clients, and lt_changes_dynamics_0 is held out entirely. All use the same Dingo platform and office, not independently participating robots. Fixed choice before evaluation: generalization to a session combining scene rearrangement and moving people.

Use the prior C13 alignment and C16 linear predictors, with no future command selection, training-only pooled scaling, 60 rounds, three local full-batch gradient steps, learning rate 0.025. Compare weighted FedAvg, uniform FedAvg, centralized training with the same number of gradient iterations, command kinematics and stationary predictions. Output translational and heading RMSE against recorded wheel odometry, NOT independent external pose ground truth. The prior decoder omits lateral command velocity, so this is not a full omnidirectional motion model. No tuning on the held-out session. Source provenance includes counts, absolute time ranges and SHA-256 per session; only dynamics_0 has an independently established expected digest. Other hashes document downloaded bytes and do not independently authenticate them. Duplicate hashes or overlapping odometry time ranges fail closed.

The pooled scaling and offline orchestration access raw client data; no privacy guarantee, independent client network, or secure aggregation. Estimated parameter payload counts 12 float64 values in each direction per client per round, excluding serialization/metadata and not measuring traffic. At 60 rounds and three clients: 34,560 bytes per FedAvg model. This is a fixed single-site study, not a fleet-generalization estimate. Physical control trials: zero. Historic #236 results and the older synthetic tests remain unchanged.

## Reproduction

Run the new workflow or place the four official reduced bags in one directory and execute:

```bash
python -m pytest -q contributions/16_federated_nav_learning/tests
python contributions/16_federated_nav_learning/experiments/eval_cross_session_fedavg.py \
  /path/to/bags --output-dir results/c16_cross_session --rounds 60
```

Local test command on the two new files: seven passed. Tested fixture contracts: complete disjoint session ranges, no held-out normalization leakage, invalid/missing/short/nonfinite inputs, duplicate and incorrect known hashes. Git blob identities of tested script and test file: 99e764b69cc872ebaf10917bb5dafc45c1d64c0a and 0cc41fb9bf7ff40ab31c9cf8bae73fecc3d0aea3. Full integration and actual bag decoding remain to be verified.
