# cybersecurity_ros2

ROS 2 security monitoring and intrusion-detection nodes for DynNav (C08 contribution).

This package implements the security layer described in C08: anomaly detectors, spoof injectors for adversarial testing, and a fusion layer that integrates IDS scores into the planner's risk estimate.

## Nodes

| Node | File | Purpose |
|------|------|---------|
| `odom_ids` | `odom_ids.py` | Odometry intrusion-detection system (CUSUM / threshold) |
| `tf_integrity_monitor` | `tf_integrity_monitor.py` | Monitors TF tree for timestamp or frame anomalies |
| `tf_integrity_monitor_cusum` | `tf_integrity_monitor_cusum.py` | CUSUM-based TF integrity monitor |
| `planner_health_monitor` | `planner_health_monitor.py` | Monitors planner latency and goal-completion health |
| `security_fusion_layer` | `security_fusion_layer.py` | Fuses IDS scores from multiple monitors into a single risk weight |
| `costmap_integrity_monitor` | `costmap_integrity_monitor.py` | Detects spoofed costmap insertions |
| `minimal_tf_publisher` | `minimal_tf_publisher.py` | Minimal TF publisher for integration testing |
| `log_ids_topics` | `log_ids_topics.py` | Logs IDS topic data to CSV for offline analysis |

### Adversarial injectors (testing only)

| Node | File | Purpose |
|------|------|---------|
| `odom_attacker` | `odom_attacker.py` | Injects odometry spoofing for adversarial robustness testing |
| `tf_spoof_injector` | `tf_spoof_injector.py` | Injects TF spoofs |
| `costmap_spoof_injector` | `costmap_spoof_injector.py` | Injects costmap spoofs |

## Related

- C08 contribution: `contributions/08_security_ids/`
- Analysis plots: `analysis/plot_ids_*.py`

---

## Navigation

- [DynNav project root](../README.md)
