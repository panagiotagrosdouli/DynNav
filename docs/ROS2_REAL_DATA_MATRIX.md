# ROS 2 real-data integration matrix

This is a navigation and acceptance guide, not a new experimental receipt. For the current per-contribution C00–C27 inventory, consult [real-data requirements](REAL_DATA_REQUIREMENTS_C00_C27.md), the [machine-readable gate](../configs/contributions/real_data_gate.json), and the [recorded-data audit](audits/REAL_DATA_REPLAY_2026-12-15.md).

## Evidence dimensions

| Dimension | Required evidence | Does not establish |
|---|---|---|
| Offline recorded replay | Pinned dataset, split, predictions and labels | Native middleware execution |
| Native ROS 2 replay | Actual topic/service transport and checked outputs | Closed-loop navigation |
| SLAM integration | Observed sensor-to-map pipeline and map provenance | Physical returnability |
| Gazebo closed loop | Simulator configuration, trajectories and outcomes | Physical safety |
| Physical robot | Commissioning, measured trials and independent safety review | Universal safety guarantees |

## Integration review

PR [#447](https://github.com/panagiotagrosdouli/DynNav/pull/447) proposes C02 held-out session DDS evaluation and C01/C05/C06/C07/C09 replay requests. Its historical results must not be attributed to current main without matching revision and execution receipts. The current main contains newer versions of the affected workflows and C05 supervisor. Preserve those versions during reconciliation.

For every contribution record the exact revision, workflow run, dataset identity, evidence dimension, outcome and remaining gap. A missing receipt is unverified, not a pass. A recorded proximity proxy is not a calibrated collision probability. No physical actuation or new experimental result is asserted by this guide.
