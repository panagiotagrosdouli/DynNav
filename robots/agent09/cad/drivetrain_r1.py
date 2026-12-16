"""R1 right-side packaging study, mm. No bearing fit or fabrication release."""
import argparse
import json
from pathlib import Path
import cadquery as cq


def build(out):
    out.mkdir(parents=True, exist_ok=True)
    parts = {}
    def cyl(r, lo, hi):
        return cq.Workplane('XZ').circle(r).extrude((hi-lo)/2, both=True).translate((0,(lo+hi)/2,85))
    def box(x,y,z,center):
        return cq.Workplane('XY').box(x,y,z).translate(center)
    def add(name,obj):
        assert obj.val().isValid() and obj.val().Volume()>0, name
        parts[name]=obj
    # Motor length rounded up from 72.5; D-flat intentionally not modeled.
    add('motor_envelope',cyl(18.5,5,78))
    add('motor_shaft_envelope',cyl(3,78,94))
    # Separate nominal-bore zones; not a model of the beam cuts or clamps.
    add('coupling_envelope',cyl(12.5,81,111).cut(cyl(3,81,96)).cut(cyl(4,96,111)))
    add('axle_envelope',cyl(4,98,202.5))
    # 3 mm motor faceplate, provisional boss opening. Six holes not final fit.
    import math
    face=box(54,3,55,(0,79.5,85.5)).cut(cyl(13,78,81))
    for i in range(6):
        a=i*math.pi/3
        face=face.cut(cyl(1.7,78,81).translate((15.5*math.cos(a),0,15.5*math.sin(a))))
    add('motor_faceplate',face)
    for i,y in enumerate((122,150)):
        add(f'bearing_{i}_envelope',cyl(11,y-3.5,y+3.5).cut(cyl(4,y-3.5,y+3.5)))
        add(f'bearing_support_{i}',box(42,8,56,(0,y,85)).cut(cyl(11,y-4,y+4)))
    add('hub_envelope',cyl(12,164,201).cut(cyl(4,164,201)))
    add('wheel_envelope',cyl(85,162.5,202.5).cut(cyl(12,162.5,202.5)))
    # Local base mockup only. Outboard support extends 4 mm beyond original plate.
    add('base_interface_envelope',box(80,149,4,(0,79.5,115)))
    assembly=cq.Assembly(name='r1_right_drivetrain')
    for name,obj in parts.items(): assembly.add(obj,name=name)
    overlaps=[]
    names=list(parts)
    for i,a in enumerate(names):
        for b in names[i+1:]:
            v=parts[a].val().intersect(parts[b].val()).Volume()
            if v>0.01: overlaps.append([a,b,round(v,6)])
    assert not overlaps, overlaps
    assembly.save(str(out/'drivetrain.step'))
    for name in ('motor_faceplate','bearing_support_0','bearing_support_1'):
        for ext in ('step','stl'): cq.exporters.export(parts[name],str(out/f'{name}.{ext}'))
    imported=cq.importers.importStep(str(out/'drivetrain.step')).val()
    assert imported.isValid() and len(imported.Solids())==len(parts)
    # 13 mm engagement each, 4 mm separation; supplier max 14.2 mm.
    assert 0<94-81<=14.2 and 0<111-98<=14.2 and 98>94
    report=dict(cadquery=cq.__version__,solid_count=len(parts),overlaps=overlaps,
        overlap_threshold_mm3=.01,step_valid=True,motor_engagement_mm=13,
        axle_engagement_mm=13,shaft_end_gap_mm=4,bearing_centers_mm=[122,150],
        wheel_center_mm=182.5,wheel_inner_face_mm=162.5,
        base_extension_mm=4,scope='right-side nominal packaging, not tolerance/retention/strength or full-robot validation')
    (out/'geometry.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report))

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--out',type=Path,required=True); build(p.parse_args().out)
