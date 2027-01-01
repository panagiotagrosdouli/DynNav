# Legacy Planning and Control Modules

## Scope and implementation status

These are historical research prototypes, not the canonical Nav2 implementation. The two grid A*entry points delegate to the canonical Python A* while retaining their historical signatures and returning None for invalid or unreachable endpoints. The DStarLite name is a compatibility alias for repeated A* and must not be used as evidence of incremental D* Lite performance.

## Algorithmic contracts

Grid RRT/RRT* check full edges and final goal connections, reject unknown cells and return None on failure. These are point-grid checks, not footprint or hardware safety validation. Frontier clustering uses four-neighbor unknown adjacency, including boundaries. Pure pursuit here returns a wrapped heading error, not a wheel or curvature command.

## Integration and limitations

Cross-folder consumers include plotting scripts in this directory and the C10 human-preference demo. Continuous PRM now uses actual neighbor edges, includes the goal, and requires an explicit collision model or free-space assumption; C10 passes a supported risk weight and uses an explicitly synthetic risk field. Other legacy modules, actual ROS 2 execution and physical evidence require separate verification. No recorded evidence has been changed.

## Regression verification

Run from repository root:

```bash
python -m pytest tests/test_legacy_modules_integration.py -q
```

For the canonical implementation, see [dynnav](../dynnav/) and the [research overview](../README.md).

---

## Navigation

- [DynNav project root](../README.md)
