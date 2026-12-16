"""Ideal overhung solid circular shaft; load screening only, no fatigue/FEA."""
import json, math

def screen(radial_n, torque_nm, diameter_mm=8, span_mm=28, overhang_mm=32.5):
    if not all(math.isfinite(x) and x>0 for x in (radial_n,torque_nm,diameter_mm,span_mm,overhang_mm)):
        raise ValueError('positive finite inputs required')
    a,b,d=span_mm/1000,overhang_mm/1000,diameter_mm/1000
    r_outer=radial_n*(a+b)/a
    r_inner=radial_n-r_outer
    moment=radial_n*b
    sigma=32*moment/(math.pi*d**3)/1e6
    tau=16*torque_nm/(math.pi*d**3)/1e6
    vm=math.hypot(sigma,math.sqrt(3)*tau)
    return dict(radial_N=radial_n,torque_Nm=torque_nm,inner_reaction_N=r_inner,outer_reaction_N=r_outer,bending_MPa=sigma,torsion_MPa=tau,von_mises_MPa=vm,coupling_reversing_rating_Nm=1.28,coupling_rating_screen=torque_nm<=1.28,material_acceptance='UNDETERMINED')

def main():
    rows=[screen(f,t) for f in (40,80,120) for t in (.687,1.28,3.334261)]
    for r in rows:
        assert math.isclose(r['inner_reaction_N']+r['outer_reaction_N'],r['radial_N'])
        assert math.isclose(r['outer_reaction_N']*28,r['radial_N']*60.5)
    assert not rows[2]['coupling_rating_screen']
    print(json.dumps(dict(scope='assumed radial load; no shaft material, fatigue, stress concentration, axial or impact validation',rows=rows),indent=2))

if __name__=='__main__': main()
