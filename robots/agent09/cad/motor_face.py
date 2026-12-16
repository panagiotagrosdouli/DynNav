"""Standalone motor faceplate coupon, not a released mounting bracket.
Manufacturer 4755: six M3 threaded holes on a regular hexagon, 15.5 mm
adjacent pitch. Maximum screw engagement 3 mm. Central boss fit TBD.
"""
import argparse, json, math
from pathlib import Path
import cadquery as cq


def build(out):
    out.mkdir(parents=True,exist_ok=True)
    pts=[(15.5*math.cos(i*math.pi/3),15.5*math.sin(i*math.pi/3)) for i in range(6)]
    part=(cq.Workplane('XY').box(60,60,4).faces('>Z').workplane()
          .hole(10).faces('>Z').workplane().pushPoints(pts).hole(3.4))
    assert part.val().isValid()
    expected=60*60*4-4*math.pi*(5**2+6*1.7**2)
    assert abs(part.val().Volume()-expected)<1e-5
    for ext in ('step','stl'):
        cq.exporters.export(part,str(out/f'motor_face_coupon.{ext}'))
    imported=cq.importers.importStep(str(out/'motor_face_coupon.step')).val()
    assert imported.isValid() and len(imported.Solids())==1
    assert abs(imported.Volume()-expected)<1e-5
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="740" height="470" viewBox="0 0 740 470">', '<rect width="740" height="470" fill="white"/>','<g stroke="#17324d" fill="none" stroke-width="1.5">','<rect x="80" y="80" width="300" height="300"/>','<circle cx="230" cy="230" r="25"/>','<circle cx="230" cy="230" r="77.5" stroke-dasharray="5 5"/>','<path d="M65 230 H395 M230 65 V395" stroke-dasharray="7 3"/>']
    for x,y in pts: svg.append(f'<circle cx="{230+5*x:.3f}" cy="{230-5*y:.3f}" r="8.5"/>')
    svg+=['<path d="M80 60 H380 M80 52 V68 M380 52 V68 M60 80 V380 M52 80 H68 M52 380 H68"/>','<path d="M307.5 221.5 L422 147 H460 M255 230 L422 200 H460 M230 152.5 L422 254 H460"/>','</g>','<g font-family="sans-serif" fill="#17324d" font-size="15">','<text x="80" y="28" font-size="21">R0 motor faceplate coupon — preliminary</text>','<text x="214" y="55">60</text>','<text x="46" y="240" transform="rotate(-90 46 240)">60</text>','<text x="470" y="150">6 × Ø3.4 through</text>','<text x="470" y="203">Ø10 provisional</text>','<text x="470" y="257">Ø31 pitch circle</text>','<text x="470" y="298">Thickness 4 mm</text>','<text x="80" y="419">Dimensions mm; no tolerances assigned. No fabrication release.</text>','<text x="80" y="443">Verify boss, screw engagement, load path and hub before use.</text>','</g></svg>']
    (out/'motor_face_coupon.svg').write_text('\n'.join(svg)+'\n')
    report=dict(step_valid=True,volume_mm3=imported.Volume(),hole_pitch_circle_mm=31,holes=6,source='https://www.pololu.com/product/4755',scope='standalone clearance coupon; not assembled; center boss and load path TBD')
    (out/'motor_face_coupon.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report))

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--out',type=Path,required=True); build(p.parse_args().out)
