"""Parametric packaging study for the DynNav C01-C26 differential-drive fleet.

Millimetres; editable STEP solids plus printable plate STL geometry. Unselected
hardware represented only by bounding envelopes. Not fabrication release.
"""
import argparse
import csv
import json
from pathlib import Path

import cadquery as cq


def box(x, y, z, center):
    return cq.Workplane("XY").box(x, y, z).translate(center)


def cylinder(radius, height, center):
    return (cq.Workplane("XY").circle(radius).extrude(height)
            .translate((center[0], center[1], center[2] - height / 2)))


def build(robot, out):
    L, W, R = (1000 * robot[k] for k in ("length_m", "width_m", "wheel_radius_m"))
    if not (400 <= L <= 600 and 280 <= W <= 380 and 70 <= R <= 110):
        raise ValueError("unsupported chassis dimensions")
    out.mkdir(parents=True, exist_ok=False)
    axle = 40.
    chassis_x = -40.
    track = W + 65.
    # Body envelope for nominal Pololu 4755 (37 mm diameter, 73 mm axial length).
    # Shaft, brackets, cable routing and tolerance stack remain unmodeled.
    motor_envelope = (45., 80., 45.)  # x, y (shaft axis), z in mm
    zbase = R + 28.
    deck_z = zbase + 65.
    holes = [(x, y) for x in (-L / 2 + 20, 0, L / 2 - 20)
             for y in (-W / 2 + 20, W / 2 - 20)]

    def plate(t):
        return (cq.Workplane("XY").box(L, W, t).edges("|Z").fillet(12)
                .faces(">Z").workplane().pushPoints(holes).hole(4.5))

    lower, upper = plate(4), plate(3)
    a = cq.Assembly(name=robot["id"] + "_packaging")
    solids = []

    def add(name, obj, color):
        shape = obj.val()
        if not shape.isValid() or shape.Volume() <= 0:
            raise ValueError("invalid solid: " + name)
        a.add(obj, name=name, color=cq.Color(*color))
        solids.append((name, shape))

    add("base_plate", lower.translate((chassis_x, 0, zbase)), (.32,.38,.43))
    add("upper_deck", upper.translate((chassis_x, 0, deck_z)), (.18,.42,.70))
    for i, (x,y) in enumerate(holes):
        standoff = (cq.Workplane("XY").circle(5).circle(2.1).extrude(61.5)
                    .translate((chassis_x+x,y,zbase+2)))
        add(f"standoff_{i+1}",standoff,(.75,.72,.55))
    for label,sign in (("left",1),("right",-1)):
        y = sign*track/2
        wheel = (cq.Workplane("XZ").circle(R).extrude(45/2,both=True)
                 .translate((axle,y,R)))
        add(label+"_wheel_envelope",wheel,(.14,.15,.17))
        motor_y = sign*(track/2-22.5-5.-motor_envelope[1]/2)
        add(label+"_motor_envelope",box(*motor_envelope,(axle,motor_y,R)),(.62,.64,.66))
    caster_x = chassis_x-L/2+65
    add("caster_ball_envelope",cq.Workplane("XY").sphere(35).translate((caster_x,0,35)),(.22,.23,.25))
    add("caster_support_envelope",box(55,55,zbase-72,(caster_x,0,(zbase+68)/2)),(.52,.54,.56))
    add("battery_envelope",box(145,75,38,(chassis_x-65,0,zbase+21)),(.68,.32,.13))
    add("computer_envelope",box(100,80,22,(chassis_x-55,0,deck_z+12.5)),(.13,.49,.32))
    add("imu_envelope",box(25,25,10,(chassis_x+15,0,deck_z+6.5)),(.45,.36,.66))
    if "lidar" in robot["sensors"]:
        add("lidar_envelope",cylinder(48,50,(chassis_x+100,0,deck_z+26.5)),(.17,.20,.24))
    for name,y in (("rgb",55),("depth",-55)):
        if name in robot["sensors"]:
            add(name+"_camera_envelope",box(55,55,45,(chassis_x+L/2-35,y,deck_z+24)),(.19,.22,.28))

    # Measure actual CAD solid distances, not only nominal coordinate gaps.
    shapes = dict(solids)
    motor_clearance = {}
    for label in ("left", "right"):
        motor = shapes[label+"_motor_envelope"]
        for neighbor, minimum in (("base_plate", 3.5), (label+"_wheel_envelope", 5.)):
            other = shapes[neighbor]
            distance = motor.distance(other)
            if distance < minimum-1e-6 or motor.intersect(other).Volume() > 1e-6:
                raise ValueError(f"motor envelope clearance failed: {label}/{neighbor}")
            motor_clearance[f"{label}_to_{neighbor}"] = distance

    for name,part in (("base_plate",lower),("upper_deck",upper)):
        cq.exporters.export(part,str(out/(name+".step")))
        cq.exporters.export(part,str(out/(name+".stl")),tolerance=.1,angularTolerance=.15)
    a.save(str(out/"assembly.step"))
    # Independent import: verify the actual emitted STEP file contains valid solids.
    imported = cq.importers.importStep(str(out/"assembly.step")).val()
    if not imported.isValid() or len(imported.Solids()) != len(solids):
        raise ValueError("STEP round-trip solid count/validity failed")
    bb=imported.BoundingBox()
    report=dict(id=robot["id"],name=robot["name"],units="mm",plate_length=L,
        plate_width=W,wheel_radius=R,wheel_track=track,plate_mount_holes=holes,
        solid_count=len(solids),step_valid=True,assembly_bbox=[bb.xlen,bb.ylen,bb.zlen],
        base_plate_center_height_mm=zbase,motor_body_envelope_mm_xyz=motor_envelope,
        motor_candidate_nominal_diameter_length_mm=[37.,73.],
        motor_candidate_source="https://www.pololu.com/product/4755",
        motor_envelope_clearances_mm=motor_clearance,
        scope="preliminary packaging CAD; not fabrication release; no hardware selected or tested")
    (out/"geometry.json").write_text(json.dumps(report,indent=2)+"\n")
    with (out/"BOM.csv").open("w",newline="") as f:
        w=csv.writer(f);w.writerow(["item","quantity","status","design requirement"])
        w.writerows([["base plate",1,"prototype geometry","4 mm candidate plate; material/strength TBD"],
            ["upper deck",1,"prototype geometry","3 mm candidate plate; material/strength TBD"],
            ["standoffs",6,"envelope","61.5 mm; thread and fastener selection TBD"],
            ["geared motor with encoder",2,"unselected","45x80x45 mm body envelope (axis y); shaft/hub/mount/wiring TBD"],
            ["wheel",2,"unselected",f"radius {R:g} mm, width 45 mm envelope"],
            ["caster",1,"unselected","35 mm radius ball envelope; load and mount TBD"],
            ["battery with BMS",1,"unselected","145x75x38 mm envelope; voltage/current/chemistry TBD"],
            ["computer",1,"unselected","100x80x22 mm envelope; thermal/power TBD"],
            ["IMU",1,"unselected","25x25x10 mm envelope"],
            ["motor driver",1,"unselected","sized to motor stall current; protection TBD"],
            ["fuse, disconnect, hardware emergency stop",1,"unselected","independent motor power interruption; rated components TBD"]])
        for s in robot["sensors"]:
            if s!="imu":w.writerow([s,1,"unselected","mount, interface, calibration and power TBD"])
    return report


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--registry",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--ids",default="all")
    args=p.parse_args()
    robots=json.loads(args.registry.read_text())["robots"]
    ids={r["id"] for r in robots} if args.ids=="all" else set(args.ids.split(","))
    if not ids or not ids<={r["id"] for r in robots}:
        p.error("unknown robot ID")
    args.out.mkdir(parents=True,exist_ok=True)
    reports=[build(r,args.out/r["id"]) for r in robots if r["id"] in ids]
    (args.out/"fleet_summary.json").write_text(json.dumps(reports,indent=2)+"\n")
    print(f"Exported and STEP-verified {len(reports)} preliminary assemblies")


if __name__=="__main__":
    main()
