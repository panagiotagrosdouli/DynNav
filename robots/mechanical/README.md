# Parametric mechanical packaging CAD — C01–C26

Preliminary mechanical packaging design, **not a fabrication release**. The common
generator derives chassis dimensions, wheel radius and sensor list from the
[registry](../../configs/contributions/robot_fleet.json). It creates 26
independently dimensioned CAD assemblies, not 26 fabricated robots. Electronics,
motors, wheels, sensor housings, caster and battery are design envelopes, not
selected manufacturer models.

## Generate the actual CAD files

```bash
python -m venv .venv-cad
source .venv-cad/bin/activate
pip install -r robots/mechanical/requirements.txt
python robots/mechanical/build_cad.py --registry configs/contributions/robot_fleet.json --out /tmp/dynnav-cad
```

Each Cxx output includes assembly.step, base_plate.step, upper_deck.step,
two STL plate meshes, geometry.json and BOM.csv. The generator reimports each
STEP assembly and checks valid solid count; this is a geometric integrity
check, not interference, tolerance, stress, mass, stability or safety validation.
The CAD study was locally executed for all 26 configurations using CadQuery
2.8.0. All 26 exported and round-tripped, 478 total solids. GitHub CI independently
repeats the generation from the full source registry and retains exported files.

Atlas: 440 x 300 mm plate, 365 mm wheel track, 85 mm wheel radius, nominal
assembled envelope 440 x 410 x 221.5 mm. Candidate base/deck thicknesses
4/3 mm, six 4.5 mm standoff holes. The generated plates do not include
final motor/caster brackets or manufacturer-specific holes.

## Before fabrication

Select actual motor, encoder, wheel, caster, battery/BMS, motor driver,
compute module and sensors from documented drawings and ratings; verify
clearance and full interference; design mounting brackets, wiring paths,
strain relief, fusing, emergency motor power disconnect, protection and
thermal provisions; calculate torque, mass distribution and tipping margin;
review structural strength and manufacturing tolerances. The CAD geometry is
not yet synchronized to new simulation inertials or sensor transforms; the
existing ROS/Gazebo model is a separate prototype. No purchase, hardware
connection, fabrication or physical movement is asserted.

[Dedicated ROS 2 simulation](../../scripts/dedicated_robot/README.md).

## Candidate electrical and drivetrain components

[Preliminary engineering screening](../electrical/README.md) records real manufacturer part candidates and analytic torque/speed/energy models for all 26 configurations. The earlier 75 x 70 x 36 mm envelope was too small for the 37 mm diameter, 73 mm axial body length of the [Pololu 4755](https://www.pololu.com/product/4755). The Agent 03 revision uses 45 x 80 x 45 mm (shaft axis Y), raises the base plate by 8 mm and reserves a 5 mm wheel-envelope gap. All 26 locally regenerated assemblies passed STEP reimport and actual CAD solid-distance checks (3.5 mm minimum base-plate gap, 5 mm minimum wheel-envelope gap, zero positive-volume intersections for these tested pairs). See [local CAD evidence summary](AGENT03_CAD_SCREEN_2026-12-16.json). Atlas revised envelope is 440 x 410 x 229.5 mm. Previous dimensions above describe the original study. The shaft, hub, motor bracket, cable bend, tolerances, full interference checks, structural strength, center of mass and stability remain open. No physical build or wiring approval is implied.

---

## Navigation

- [DynNav project root](../../README.md)
- [Parent directory guide](../README.md)
