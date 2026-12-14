# First contribution-native robot missions

The four named Gazebo models Atlas (C01), Aegis (C03), Odysseus (C04), and Scout (C07) execute outputs of their existing contribution modules. Wheel odometry supplies control feedback; an independent simulator pose topic evaluates arrival. This controlled known-map trial is deliberately distinct from learned-policy, real dataset and physical robot claims.

| Robot | Actual method invoked | Evidence limit |
|---|---|---|
| C01 Atlas | Original ERGO optimal A* | No neural checkpoint invoked |
| C03 Aegis | Original belief-space A* | Synthetic additive covariance, not calibrated risk |
| C04 Odysseus | Returnability map and hard-capped soft I/R A* outward and back | Known static map and declared synthetic risk patch |
| C07 Scout | Original safe NBV score and selected route | Known-map count is an expected-view proxy, not measured information gain |

[Native mission workflow](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/research-robot-missions.yml). It retains original plan, wheel odometry, independent world pose, final and outbound errors, and per-robot SVG trajectory views. A successful commissioning result does not establish physical safety or algorithm superiority. C05 is separately wired in fleet commissioning. Remaining contribution algorithms are not claimed integrated by this file.
