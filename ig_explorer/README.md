# ig_explorer

ROS 2 package for information-gain based exploration in DynNav.

This package implements a next-best-view / frontier exploration node that selects navigation goals to maximise information gain (reduce map uncertainty), complementing the C07 next-best-view contribution.

## Package structure

```text
ig_explorer/
├── ig_explorer/        # Python package (ROS 2 node)
│   └── __init__.py
├── test/               # Package tests
├── package.xml
├── setup.cfg
└── setup.py
```

## Building

```bash
cd /path/to/ros2_ws
colcon build --packages-select ig_explorer
source install/setup.bash
```

## Running

```bash
ros2 run ig_explorer ig_explorer_node
```

## Related

- C07 next-best-view contribution: `contributions/07_next_best_view/`
- Nav2 bringup: `ros2_ws/src/dynnav_bringup/`

---

## Navigation

- [DynNav project root](../README.md)
