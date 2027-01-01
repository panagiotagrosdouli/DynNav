# Physical platform — preliminary electromechanical screening C01–C26

This is a candidate common platform for the 26 contributions, not a released
electrical schematic, pin-level wiring plan, finished firmware, or fabricated robot.
Candidate parts were checked against manufacturer pages on 2026-12-14:
[Pololu 4755 motor](https://www.pololu.com/product/4755),
[Pololu 2991 driver](https://www.pololu.com/product/2991),
[Raspberry Pi 5](https://www.raspberrypi.com/products/raspberry-pi-5/),
[Slamtec A2 specification](https://www.slamtec.com/en/lidar/a2spec).
The motor is 12 V nominal, 100 rpm unloaded, 6533 quadrature counts per output
revolution, and 5.5 A theoretical stall current. The gearbox continuous load
guideline is 10 kgf cm; manufacturer recommends operating at <=25% stall
current. The driver current rating does not protect the motor by itself.

## Analytic sizing

Gross mass 6 kg and 8 kg stress case (not measured), 5 degree uphill slope,
0.20 m/s speed, 0.20 m/s^2 acceleration, rolling resistance 0.03 and torque
reserve 1.5. Wheel radius comes from each registry entry. Force:
F=m(a+g sin(theta)+Crr g cos(theta)); per-wheel design torque = 1.5 F r/2.
The linear motor current/speed model uses the vendor's no-load and extrapolated
stall values, and screens against both current and continuous gearbox limit.
It omits slip, load transfer, wheel/gear losses beyond the vendor approximation,
temperature, dynamic turns, stopping distance and regenerative transients.
A screen pass is not approval for real hardware.

## Power and control architecture (requirements only)

Protected certified battery pack -> rated isolation/fusing -> separate motor
and compute power branches. Motor branch needs independent latching emergency
power disconnect, regulated motor rail with regenerative-energy management,
and current-limited H bridges (one per motor). Compute branch needs correctly
rated USB-C PD supply for Pi 5 and independently specified sensor supplies.
A dedicated local MCU is required for encoder acquisition, wheel velocity loop,
current/temperature monitoring and command timeout; motor enables default
off, restart requires deliberate local authorization. The MCU cannot replace
the independent physical emergency stop. No direct battery-to-motor connection
is approved and no live motor commands or wiring pinout are supplied here.

The nominal energy example uses 12.8 V x 10 Ah, 80% usable, 85% conversion
efficiency and assumed compute/sensor/motor average consumption. Actual battery
voltage range, BMS, current protection, fuse rating, conductor gauge, converter
transients, thermal limits and charging require a selected certified pack and
qualified engineering review before wiring. Do not select fuses from the
average load estimate or stall figure alone.

## Mechanical integration blockers

The previous CAD motor envelope was 75 x 70 x 36 mm; the candidate motor body
diameter is 37 mm, so the existing 36 mm height does not fit even before brackets.
Wheel hub and bearing loads, motor mount bolt pattern, cable bend space,
battery packaging and motor rail components must be redesigned/verified against
actual manufacturer drawings. No claim that previous CAD is fabrication-ready.
The camera-only models need a physical LiDAR if the common LiDAR SLAM stack is
used. C06 resource telemetry, C15 native event sensing, C09/C16/C26 multi-agent
work and C23/C24 calibrated vision need additional research-specific hardware
or datasets; a common base does not meet these contribution gates.

## Reproduce

```bash
python -m unittest discover -s robots/electrical -p 'test_*.py'
python robots/electrical/size_platform.py --out /tmp/dynnav-hardware-sizing
```

The CI retains actual computed JSON/CSV for all 26 configurations and both
mass cases. No physical actuation, purchase, or fabrication has occurred.
See [mechanical CAD](../mechanical/README.md) and
[dedicated simulator](../../scripts/dedicated_robot/README.md).

## Agent 03 preliminary motor body packaging revision (2026-12-16)

The original 36 mm height / 70 mm axial envelope deficiency has been addressed in the preliminary CAD generator with 45 x 80 x 45 mm nominal body space, shaft axis Y, and a raised plate. [Local measured CAD clearances and STEP reimport summary](../mechanical/AGENT03_CAD_SCREEN_2026-12-16.json). This is body-envelope screening only: shaft and hub dimensions, mounting brackets, wiring, electrical/thermal design and structural review remain blockers. No fabricated or energized hardware.

---

## Navigation

- [DynNav project root](../../README.md)
- [Parent directory guide](../README.md)
