# Atlas · Physical validation

[Research page](README.md) · [Platform](robot/README.md) · [Physical protocol](PHYSICAL_ROBOT_PROTOCOL.md)

**Status:** No verified physical C01 trials. External recorded maps support offline evaluation; Gazebo supports simulated execution.

## Validation programme

| Stage | Required evidence |
|---|---|
| Hardware commissioning | Calibrated sensors, supervised operation and emergency stop |
| Localization | Independent reference trajectory and synchronized timestamps |
| Planning | Matched start/goal queries and reference optimal costs |
| Execution | Goal completion, tracking error and intervention records |
| Comparative evaluation | Independent sites, repeated trials and timing |

The [full validation record](PHYSICAL_VALIDATION_RECORD.md) retains the historical offline pilot, implementation inventory, execution instructions and acceptance gates. The [native Nav2 commissioning](NATIVE_NAV2_COMMISSIONING.md) is a separate software integration result.
