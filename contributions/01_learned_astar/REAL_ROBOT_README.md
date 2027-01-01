<h1 align="center">Atlas · Physical Validation</h1>
<p align="center">C01 · Experimental protocol for learning-augmented navigation</p>

<p align="center"><img src="robot/overview.svg" width="600" alt="Atlas engineering schematic"></p>

*Engineering schematic; not fabricated hardware.*

[Research page](README.md) · [Platform](robot/README.md) · [Physical protocol](PHYSICAL_ROBOT_PROTOCOL.md)

**Status:** No verified physical C01 trials. External recorded maps support offline evaluation; Gazebo supports simulated execution.

## Validation programme

The primary comparison should use identical maps, start–goal pairs and cost models for classical A* and learned tie-breaking. Report search cost, expansions and planning latency separately from tracking error and mission completion.

| Stage | Required evidence |
|---|---|
| Hardware commissioning | Calibrated sensors, supervised operation and emergency stop |
| Localization | Independent reference trajectory and synchronized timestamps |
| Planning | Matched start/goal queries and reference optimal costs |
| Execution | Goal completion, tracking error and intervention records |
| Comparative evaluation | Independent sites, repeated trials and timing |

The [full validation record](PHYSICAL_VALIDATION_RECORD.md) retains the historical offline pilot, implementation inventory, execution instructions and acceptance gates. The [native Nav2 commissioning](NATIVE_NAV2_COMMISSIONING.md) is a separate software integration result.

---

## Navigation

- [DynNav project root](../../README.md)
- [Parent directory guide](README.md)
