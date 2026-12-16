# R1 right-side drivetrain engineering study — 2026-12-16

Session starting SHA 82b6094cee7089dfe48054be8746b96cb2af0a8c; main d30311f9627a68a01fcbfdcab26ecbe8fc26f185. The global ownership protocol assigns mechanical/electrical/embedded hardware to Agent 09, integration and merge to Agent 12. All files in owned subtree. R0 preserved unchanged. No central registry found on main at this revision; coordinate via PR #520 and agent state. No agent acknowledgement inferred.

## Design and source basis

R0 motor-to-wheel gap of 21 mm exceeds 16 mm shaft length. R1 is a standalone right-side packaging alternative, not a fully revised robot. Keep nominal 85 mm wheel radius and 365 mm track. Move motor inward, use separate supported 8 mm axle. Manufacturer pages checked 2026-12-16:
- Pololu 4755 https://www.pololu.com/product/4755/specs : 37 mm diameter, 72.5 mm body length, 6 mm D-shaped shaft 16 mm long; model rounds length up to 73 mm.
- Ruland MWC25-8-6-SS https://www.ruland.com/mwc25-8-6-ss.html : 25 mm OD, 30 mm length, bores 8/6 mm, maximum insertion 14.2 mm, reversing torque 1.28 Nm, no axial force permitted, full bearing support required. Confirm D-shaft grip with supplier; no suitability or price claim.
- SKF 608-2RSH https://www.emarketplace.in.skf.com/deep-groove-ball-bearing/608-2rsh : 8 x 22 x 7 mm envelope. Four candidate bearings for two sides; bearing life, fit, axial location, seal suitability not verified. Prices unverified.

Motor face y=78; shaft ends y=94; coupling y=81..111; axle starts y=98. Both shafts penetrate 13 mm, 4 mm internal end gap. Bearing centers y=122,150; wheel center y=182.5, inner face y=162.5. Local base extension to y=154 (4 mm beyond R0). Two mirrored motor bodies would have nominal 10 mm rear gap, but cable access and encoder cap clearance not validated. Preliminary faceplate central opening reduced from 28 to 26 mm during iteration because 28 mm opening would intersect bolt holes; remaining nominal web only 0.8 mm, needs real boss/fastener fit and strength redesign. No retention, fits, shaft shoulders, clamping flats, guards, wheel attachment, mounting fasteners, chassis reinforcement or assembly sequence verified.

## Reproduction and tests

```sh
python robots/agent09/cad/drivetrain_r1.py --out /tmp/agent09-r1
python robots/agent09/engineering/axle_screen.py
```

Actual CadQuery 2.8.0 execution: 12 valid solids, 66 pairwise volume checks with no overlap above 0.01 mm3, 4 STEP and 3 STL files, assembly STEP reimport valid with 12 solids. Three STL files tested locally in Trimesh: watertight and consistent winding. Retained summaries r1_geometry.json and r1_mesh_checks.json; exported files local only. No FEA, tolerance fit, fatigue, physical test or independent reproduction. FutureWarning from CadQuery save API, no execution failure.

Ideal overhung beam model: 28 mm bearing span, 32.5 mm wheel-center overhang, solid 8 mm diameter, assumed radial loads 40/80/120 N, torques 0.687/1.28/3.334261 Nm. Nine cases executed with force and moment equilibrium assertions. At 80 N and 0.687 Nm, inner reaction -92.857 N, outer +172.857 N, bending 51.725 MPa, torsion 6.834 MPa, von Mises 53.062 MPa. Shaft material and allowable stress unknown; no structural pass. All 3 stall torque scenarios fail conservative reversing coupling rating, even though nominal 0.687 Nm screen passes. Do not energize: independently reviewed torque/current limitation, stall/transient behavior and shaft slip/fatigue evaluation are required. No claim that coupling survives fault loads.

## Agent 12 handoff

Acceptance for preliminary source integration ONLY: reproduce R0/R1 CAD and host guard, confirm source/evidence boundary, preserve all original robot assets, no physical-use approval; check mandatory CI and protections. PR may be reviewed without waiting for physical completion. Existing Vercel bot reported automatic preview deployment rate-limit failure (more than 100/day); no deployment requested or initiated manually. Agent 05 owns deployment; Agent 12 resolves relevance to merge gate. No bypass or paid changes. Agent 11: retain existing twin until real axle/hub mass and collision geometry are approved; no change to simulation geometry. Agent 03: no kinematic changes proposed, no ROS contract accepted. Agent 07: independently reproduce scoped geometry and host tests. No shared subsystem edits. Physical commissioning BLOCKED_EXTERNAL: selected parts, authorized operator, equipment, reviewed safety plan absent.
