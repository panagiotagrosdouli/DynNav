# Planner comparison on synthetic grids

60 random 10×10 grids, seed 0, 5 hazards each, half of them placed on a shortest route. Every route is scored by the same exact model.

| Planner | Chance to return | Gain over A* (95% interval) | Extra steps | No route | Expanded | Time (ms) |
|---|---:|---:|---:|---:|---:|---:|
| A* | 0.741 | – | 0.00 | 0 | 60 | 1.07 |
| Risk-aware A* | 0.850 | +0.109 (+0.045 to +0.185) | 0.27 | 0 | 56 | 172.58 |
| History-aware | 0.948 | +0.208 (+0.123 to +0.298) | 0.13 | 0 | 122 | 403.83 |
| Compressed history | 0.948 | +0.208 (+0.123 to +0.298) | 0.13 | 0 | 122 | 408.26 |
| Return cut (approximate) | 0.943 | +0.202 (+0.118 to +0.292) | 0.13 | 0 | 122 | 163.60 |
| Robust (worst dependence) | 0.948 | +0.208 (+0.123 to +0.298) | 0.13 | 0 | 122 | 2250.45 |
| Belief (arming 0.7) | 0.948 | +0.208 (+0.123 to +0.298) | 0.13 | 0 | 122 | 876.48 |
| Safe return >= 0.8 | 1.000 | +0.212 (+0.122 to +0.307) | 0.07 | 4 | 122 | 410.31 |

Synthetic scenes only. A planner that refuses a route is averaged over the scenes where it found one. Times depend on the computer.
