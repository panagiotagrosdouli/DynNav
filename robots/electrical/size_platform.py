"""Preliminary two-wheel traction and energy model; not a hardware safety rating."""
import argparse
import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def calculate(robot, motor, mass_kg, grade_deg, accel, speed, crr, reserve):
    values=(mass_kg,grade_deg,accel,speed,crr,reserve,robot["wheel_radius_m"])
    if not all(math.isfinite(x) for x in values):
        raise ValueError("nonfinite design input")
    if not (mass_kg > robot["mass_kg"] and 0 <= grade_deg <= 15 and
            accel >= 0 and speed > 0 and 0 <= crr < 1 and reserve >= 1 and
            robot["wheel_radius_m"] > 0):
        raise ValueError("invalid design input; gross mass must exceed modeled chassis mass")
    g=9.80665
    theta=math.radians(grade_deg)
    r=robot["wheel_radius_m"]
    force=mass_kg*(accel+g*math.sin(theta)+crr*g*math.cos(theta))
    torque=force*r/2
    required=reserve*torque
    stall=motor["stall_torque_kgf_cm"]*.0980665
    i0=motor["no_load_current_A"]
    istall=motor["stall_current_A"]
    # Ideal linear DC motor approximation using manufacturer extrapolations.
    current=i0+(istall-i0)*required/stall
    rpm_loaded=motor["no_load_rpm"]*(1-required/stall)
    rpm_required=60*speed/(2*math.pi*r)
    current_limit=istall*motor["recommended_stall_current_fraction"]
    continuous_limit=min(motor["continuous_gearbox_limit_kgf_cm"]*.0980665,
                         stall*(current_limit-i0)/(istall-i0))
    return dict(id=robot["id"],name=robot["name"],gross_mass_kg=mass_kg,
        modeled_chassis_mass_kg=robot["mass_kg"],wheel_radius_m=r,grade_deg=grade_deg,
        acceleration_m_s2=accel,design_speed_m_s=speed,rolling_resistance_coefficient=crr,
        torque_reserve_factor=reserve,tractive_force_N=force,
        wheel_torque_Nm=torque,design_wheel_torque_Nm=required,
        modeled_current_A_per_motor=current,modeled_loaded_rpm=rpm_loaded,
        required_rpm=rpm_required,screening_continuous_torque_limit_Nm=continuous_limit,
        recommended_current_A=current_limit,
        nominal_distance_per_encoder_count_m=2*math.pi*r/motor["encoder_counts_per_output_rev"],
        torque_screen_pass=required<=continuous_limit,
        speed_screen_pass=rpm_required<=rpm_loaded,
        physical_trials=0,scope="analytic screening only; not measured motor duty or safety")


def energy(motor):
    # Assumed battery energy, converter efficiency and average loads.
    # No battery or converter has been selected; no direct 4S battery-to-12V motor connection.
    nominal_Wh=12.8*10.
    usable_fraction=.8
    efficiency=.85
    compute_W=15.
    sensors_W=8.
    motor_average_A_each=.8
    output_average_W=compute_W+sensors_W+2*motor["voltage_V"]*motor_average_A_each
    return dict(assumed_battery_nominal_Wh=nominal_Wh,assumed_usable_fraction=usable_fraction,
                assumed_conversion_efficiency=efficiency,assumed_compute_W=compute_W,
                assumed_sensors_W=sensors_W,assumed_average_motor_A_each=motor_average_A_each,
                modeled_average_output_W=output_average_W,
                modeled_runtime_h=nominal_Wh*usable_fraction*efficiency/output_average_W,
                theoretical_both_motors_stall_A=2*motor["stall_current_A"],
                theoretical_both_motors_stall_W=2*motor["stall_current_A"]*motor["voltage_V"],
                scope="energy illustration only; stall is a fault, not permissible operation")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--registry",type=Path,default=ROOT/"configs/contributions/robot_fleet.json")
    p.add_argument("--parts",type=Path,default=Path(__file__).with_name("candidate_parts.json"))
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    robots=json.loads(args.registry.read_text())["robots"]
    motor=json.loads(args.parts.read_text())["motor"]
    rows=[calculate(r,motor,m,5.,.2,.2,.03,1.5) for r in robots for m in (6.,8.)]
    args.out.mkdir(parents=True,exist_ok=True)
    (args.out/"sizing.json").write_text(json.dumps({"rows":rows,"energy":energy(motor)},indent=2,allow_nan=False)+"\n")
    with (args.out/"sizing.csv").open("w",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps({str(m):{"torque_pass":sum(r["torque_screen_pass"] for r in rows if r["gross_mass_kg"]==m),
                            "speed_pass":sum(r["speed_screen_pass"] for r in rows if r["gross_mass_kg"]==m)}
                      for m in (6.,8.)},indent=2))


if __name__=="__main__":
    main()
