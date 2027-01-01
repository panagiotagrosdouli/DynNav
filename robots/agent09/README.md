# Agent 09 — Reference R0 (preliminary, no fabrication release)

Base: d30311f9627a68a01fcbfdcab26ecbe8fc26f185. Scope: Atlas-derived differential drive, preserve original 26 models unchanged. C00/C27 share reference only. Registry-level requirements trace in traceability.json; not exhaustive review of every experiment. Existing mechanical/build_cad.py and electrical/size_platform.py retained. No tracked STEP/STL/URDF/KiCad files found in initial tree; 26 SDFs present. Prior CAD round-trip results are historical, not rerun here.

## Reproduce non-actuating checks

From repository root, with CadQuery 2.8.0 installed:

```sh
python robots/agent09/cad/reference.py --out /tmp/agent09-cad
python robots/agent09/engineering/sizing.py
g++ -std=c++17 -Wall -Wextra -Werror -pedantic robots/agent09/firmware/guard.cpp -o /tmp/agent09-guard
/tmp/agent09-guard
```

Local execution: 23 valid solids, 6 STEP and 5 STL exports; original 58 mm cradle overlapped base by 1728 mm3 each, corrected to 54 mm. Pairwise intersection volume <=0.01 mm3; assembly STEP round-trip passed. Envelope 440x405x236.5 mm. Bore 40 mm around 37 mm motor has nominal radial clearance 1.5 mm, NOT retention. Minimum non-wheel/caster geometry height 59 mm. Outputs generated locally; binary exports and STEP files not uploaded to GitHub in this revision. CAD source is committed and regenerates them. No mesh/FEA/manufacturing approval. Need actual motor mount, bearings, shafts, hub, caster, fasteners, cable restraints, sensor mounting, tolerances, access, mass and collision dynamics. No verified physical dimensions.

## Electrical draft and review gates

Battery/BMS -> rated isolator and protection -> independent latching hardware motor disconnect -> regulated 12 V motor bus with regenerative energy handling -> two current-limited H bridges. Separate protected logic branch -> 5 V USB-C PD compute and selected sensors. MCU monitors encoder, current, voltage, temperature, sensor/command age; default inhibited motor enables, independent hardware watchdog; external physical stop dominates MCU. Driver 2991 sleep input defaults HIGH: require independent hardware inhibit/default-off, do not rely on reset firmware. Ground/return topology, fuse interruption, conductor size, connector keys and pinout, EMC, transient limits, cutoff/reset behavior all unresolved. Not a wiring plan. No PCB/ERC/DRC; defer pending selected parts, connector requirements and qualified safety review.

Sizing: 6/8 kg assumed gross, CoM (-50,0,130) mm relative to axle at ground, caster -165 mm, 365 mm track; mu=0.4 assumed, rolling resistance 0.03, acceleration 0.2 m/s2, design speed 0.2 m/s. Six cases 0/5/10 degrees; 10 degree fails torque and traction reserve at both masses. 5 degree 8 kg: 0.687 Nm design torque, 23.91 N per drive wheel, 0.112 m lateral cross-section margin (not perpendicular edge distance). Assumed energy 128 Wh, 80% usable, 85% conversion, 42.2 W output and 7.45 W converter loss, 2.06 h modeled runtime; 11 A two-motor theoretical stall (fault). Not measured. CoM not computed from actual parts, no thermal or stress validation.

## Interfaces for coordination (proposed, unacknowledged)

03: ROS /cmd_vel supervisor to wheel targets in m/s; /odom, /joint_states, /imu/data, /battery_state, /diagnostics, /scan and TF; monotonic local receive time, sequence/CRC/source freshness to be implemented. No motor motion on host startup. 11: axle at x=0, track .365 m, wheel radius .085 m, caster x=-.165 m; verify optical frames/inertials from selected hardware before updating SDF/URDF. 06: log independent current/voltage, clocks, ground truth, calibration, source IDs, stop events. 12: integrate only after review; no main merge. No other agent acknowledgement claimed.

## Safety and commissioning

BLOCKED_EXTERNAL: hardware, authorized operator, qualified electrical/mechanical review and supervised test plan unavailable. Do not energize. Risk gates: crush/entanglement -> guards and exclusion; battery/fire -> selected protected pack and fault protection; unintended motion -> independent physical cutoff plus hardware watchdog; stale sensors/commands -> latched fault and manual reset; tip/slip -> measured CoM, floor traction and stability; EMC/thermal -> measured temperature, transients and interference. Bench sequence after authorization: de-energized inspection, continuity and isolation, independent stop and default-off under qualified review, sensor/time/encoder calibration, restrained current-limited tests, supervised low-speed commissioning. Record raw logs, serials, calibrated instrumentation, operator, firmware SHA, failure and intervention. No physical trial or certification. Host C++ guard is logic-only, no board I/O, transport replay/CRC or hardware interlock implemented.

---

## Navigation

- [DynNav project root](../../README.md)
- [Parent directory guide](../README.md)
