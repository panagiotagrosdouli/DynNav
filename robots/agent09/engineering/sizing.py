"""Assumption-only quasi-static design screen; SI units, no measured data."""
import json, math

def screen(m, grade=5, a=.2, speed=.2, crr=.03, mu=.4):
    g=9.80665; t=math.radians(grade); r=.085; h=.13; x=-.05; L=.165; half_track=.1825
    # Rear caster at -L, drive axle at 0. Uphill acceleration unloads drive axle.
    normal=m*g*math.cos(t); shift=h*(g*math.sin(t)+a)/(g*math.cos(t))
    x_eff=x-shift; drive=normal*(x_eff+L)/L; caster=normal-drive
    # Lateral margin at the effective longitudinal CoM, triangular support polygon.
    lateral=half_track*(x_eff+L)/L
    force=m*(a+g*math.sin(t)+crr*g*math.cos(t)); torque=1.5*force*r/2
    stall=34*.0980665; current=.2+(5.5-.2)*torque/stall; rpm=100*(1-torque/stall)
    continuous=min(10*.0980665,stall*(.25*5.5-.2)/(5.5-.2))
    return dict(mass_kg=m,grade_deg=grade,assumed_com_m=[x,0,h],drive_wheel_load_N=drive/2,caster_load_N=caster,fore_margin_m=-x_eff,rear_margin_m=L+x_eff,lateral_margin_m=lateral,tractive_force_N=force,design_torque_Nm=torque,modeled_current_A=current,required_rpm=60*speed/(2*math.pi*r),loaded_rpm=rpm,continuous_torque_limit_Nm=continuous,traction_reserve_pass=mu*drive>=1.5*force,torque_pass=torque<=continuous,speed_pass=60*speed/(2*math.pi*r)<=rpm,static_support_pass=0<drive<normal)

def power():
    output=15+8+2*12*.8; eta=.85
    return dict(assumed_battery_Wh=128,assumed_output_W=output,input_W=output/eta,nominal_input_A=output/eta/12.8,converter_loss_W=output*(1/eta-1),runtime_h=128*.8*eta/output,theoretical_motor_stall_A=11,scope='not measured; battery and thermal components unselected')

if __name__=='__main__':
    rows=[screen(m,g) for m in (6,8) for g in (0,5,10)]
    assert all(abs(2*r['drive_wheel_load_N']+r['caster_load_N']-r['mass_kg']*9.80665*math.cos(math.radians(r['grade_deg'])))<1e-9 for r in rows)
    assert screen(8)['design_torque_Nm']>screen(6)['design_torque_Nm']
    print(json.dumps(dict(rows=rows,power=power()),indent=2))
