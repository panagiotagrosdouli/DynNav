# C01 — fresh pairwise linear and MLP training (2026-12-13)

Executed in isolated JS on actual recorded-derived Intel and MIT third-floor maps. Intel mirror source 3017aff0d227860e611cff1370e3d43d3d2488be (3,738,613 bytes), MIT e6dc6aaceb44eaca7b628e59cfff9646ef15205b (8,305,404 bytes); connector blob IDs and lengths verified, native hash replay pending. Source rights and map calibration remain unresolved. No raw bytes redistributed.

Training labels: among nodes with optimal primary f=C*, pair nodes of identical h; positive iff d(s,u)+d(u,t)=C*. Use 24 sampled goals, one reachable start per goal, 16 eligible queries, 48 pairs each sampled with replacement (768 pairs). Standardize 12 input features on training pairs only. Train linear and 8-hidden-unit tanh MLP with pairwise logistic loss, 30 epochs, equal pair presentations, fixed initialization/order, SGD .005 and L2 .001. Neither target map nor its labels enter training; test map/tasks already exposed by previous experiment, so not prospective confirmation. Only one seed and architecture width; no hyperparameter sweep. Model weights and normalization retained.

| Model | Initial loss | Final loss |
|---|---:|---:|
| linear | 0.69315 | 0.30403 |
| mlp8 | 0.69427 | 0.22147 |

96 fixed MIT third-floor tasks, ALT16 primary, same oracle-free planner, lazy learned ranks, exact independent BFS and path checks: 384/384. No timing claims.

| Method | Mean expansions | Saving vs Euclidean % |
|---|---:|---:|
| euclidean | 205.10 | 0.00 |
| classic | 227.22 | -10.78 |
| linear | 222.61 | -8.54 |
| mlp8 | 218.86 | -6.71 |

This is a fresh trained-model exploratory comparison, not a confirmed learned advantage. Compare strong Euclidean control and retain negative results. No CNN/GNN/Transformer or physical experiment executed. Native CLI replay and full CI pending.

```sh
node experiments/train_real_plateau_transfer.mjs /path/to/intel.json /path/to/mit.log results/mit_third_floor_2026-12-13.json
```
