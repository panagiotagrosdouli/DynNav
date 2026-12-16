"""Preliminary Atlas-derived reference geometry in mm. No fabrication release."""
import argparse, json
from pathlib import Path
import cadquery as cq


def build(out):
    out.mkdir(parents=True, exist_ok=True)
    parts = {}
    def add(name, solid):
        assert solid.val().isValid() and solid.val().Volume() > 0, name
        parts[name] = solid
    def box(a,b,c,x,y,z):
        return cq.Workplane('XY').box(a,b,c).translate((x,y,z))
    def plate(t,z):
        holes=[(x,y) for x in (-200,0,200) for y in (-130,130)]
        return (cq.Workplane('XY').box(440,300,t).edges('|Z').fillet(10)
                .faces('>Z').workplane().pushPoints(holes).hole(4.5)
                .translate((-40,0,z)))
    add('base',plate(4,115))
    add('deck',plate(3,180))
    for i,x in enumerate((-240,-40,160)):
        for j,y in enumerate((-130,130)):
            add(f'spacer_{i}_{j}',cq.Workplane('XY').circle(5).circle(2.25).extrude(61.5).translate((x,y,117)))
    for side in (-1,1):
        # Axle along Y; motor shell only, shaft/hub/fasteners not selected.
        add(f'wheel_{side}',cq.Workplane('XZ').circle(85).extrude(20,both=True).translate((0,side*182.5,85)))
        add(f'motor_{side}',cq.Workplane('XZ').circle(18.5).extrude(36.5,both=True).translate((0,side*105,85)))
        # Clearance cradle blank: bore 40 mm; no verified motor retention pattern.
        cradle=cq.Workplane('XZ').center(0,0).rect(54,54).extrude(8,both=True).translate((0,side*105,86))
        bore=cq.Workplane('XZ').circle(20).extrude(10,both=True).translate((0,side*105,85))
        add(f'cradle_{side}',cradle.cut(bore))
    add('caster_envelope',cq.Workplane('XY').sphere(35).translate((-165,0,35)))
    add('caster_riser',box(55,55,43,-165,0,91.5))
    add('battery_envelope',box(145,75,38,-100,0,136))
    add('compute_envelope',box(100,80,22,-100,0,193))
    add('imu_envelope',box(25,25,10,-10,0,186.5))
    add('lidar_adapter_blank',box(110,110,5,75,0,184))
    add('lidar_envelope',cq.Workplane('XY').circle(48).extrude(50).translate((75,0,186.5)))
    add('camera_adapter_blank',box(55,65,4,150,90,183.5))
    add('camera_envelope',box(50,55,45,150,90,208))
    assembly=cq.Assembly(name='reference_r0')
    for name,obj in parts.items():
        assembly.add(obj,name=name)
    intersections=[]
    names=list(parts)
    for i,a in enumerate(names):
        for b in names[i+1:]:
            v=parts[a].val().intersect(parts[b].val()).Volume()
            if v>0.01: intersections.append([a,b,round(v,5)])
    assert not intersections, intersections
    assembly.save(str(out/'assembly.step'))
    for name in ('base','deck','cradle_1','lidar_adapter_blank','camera_adapter_blank'):
        for ext in ('step','stl'):
            cq.exporters.export(parts[name],str(out/f'{name}.{ext}'))
    imported=cq.importers.importStep(str(out/'assembly.step')).val()
    assert imported.isValid() and len(imported.Solids())==len(parts)
    bb=imported.BoundingBox()
    report=dict(cadquery=cq.__version__,solid_count=len(parts),positive_volume_intersections=intersections,intersection_threshold_mm3=.01,step_valid=True,bbox_mm=[bb.xlen,bb.ylen,bb.zlen],motor_radial_cradle_clearance_mm=1.5,ground_clearance_excluding_wheels_caster_mm=59,scope='packaging geometry; no fastener, hub, retention, tolerance or structural approval')
    (out/'geometry.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report))

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--out',type=Path,required=True); build(p.parse_args().out)
