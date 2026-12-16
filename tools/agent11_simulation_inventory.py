#!/usr/bin/env python3
"""Read-only SDF inventory; structural findings are not runtime evidence."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET


def audit_model(path, expected_name):
    raw = path.read_bytes()
    root = ET.fromstring(raw)
    models = root.findall('model')
    if len(models) != 1:
        raise ValueError('expected exactly one top-level model')
    model = models[0]
    links = model.findall('link')
    joints = model.findall('joint')
    names = {link.get('name') for link in links}
    joint_names = {joint.get('name') for joint in joints}
    issues = []
    masses = []
    if model.get('name') != expected_name:
        issues.append('unexpected model name')
    if None in names or len(names) != len(links):
        issues.append('missing or duplicate link names')
    if None in joint_names or len(joint_names) != len(joints):
        issues.append('missing or duplicate joint names')
    for link in links:
        name = link.get('name')
        for kind in ('visual', 'collision'):
            if not link.findall(f'{kind}/geometry/*'):
                issues.append(f'{name}: missing {kind} geometry')
        try:
            mass = float(link.findtext('inertial/mass', 'nan'))
            if not math.isfinite(mass) or mass <= 0:
                raise ValueError
            masses.append(mass)
            ixx, iyy, izz, ixy, ixz, iyz = (
                float(link.findtext(f'inertial/inertia/{k}', 'nan'))
                for k in ('ixx', 'iyy', 'izz', 'ixy', 'ixz', 'iyz')
            )
            det = (ixx * iyy * izz + 2 * ixy * ixz * iyz
                   - ixx * iyz**2 - iyy * ixz**2 - izz * ixy**2)
            if not all(map(math.isfinite, (ixx, iyy, izz, ixy, ixz, iyz, det))):
                raise ValueError
            if not (ixx > 0 and ixx * iyy - ixy**2 > 0 and det > 0):
                raise ValueError
        except (ValueError, OverflowError):
            issues.append(f'{name}: invalid mass or non-positive-definite inertia')
    for joint in joints:
        if joint.findtext('parent') not in names or joint.findtext('child') not in names:
            issues.append(f"{joint.get('name')}: unresolved joint endpoint")
    drive = model.find("plugin[@name='gz::sim::systems::DiffDrive']")
    if drive is None:
        issues.append('missing DiffDrive declaration')
    else:
        for side in ('left_joint', 'right_joint'):
            if drive.findtext(side) not in joint_names:
                issues.append(f'DiffDrive: unresolved {side}')
        for key in ('wheel_radius', 'wheel_separation'):
            try:
                value = float(drive.findtext(key, 'nan'))
                if not math.isfinite(value) or value <= 0:
                    raise ValueError
            except ValueError:
                issues.append(f'DiffDrive: invalid {key}')
    return {
        'sdf_sha256': hashlib.sha256(raw).hexdigest(),
        'model_name': model.get('name'), 'links': len(links), 'joints': len(joints),
        'visuals': len(model.findall('.//visual')),
        'collisions': len(model.findall('.//collision')),
        'inertials': len(model.findall('.//inertial')),
        'mesh_geometries': len(model.findall('.//mesh')),
        'declared_total_link_mass_kg': math.fsum(masses) if len(masses) == len(links) else None,
        'sensor_types': [s.get('type') for s in model.findall('.//sensor')],
        'sensor_noise_blocks': len(model.findall('.//sensor//noise')),
        'plugins': [p.get('name') for p in model.findall('plugin')],
        'structural_issues': issues,
        'runtime_status': 'not_assessed', 'physical_calibration': 'not_assessed',
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    root = args.root.resolve()
    registry = json.loads((root / 'configs/contributions/robot_fleet.json').read_text())['robots']
    ids = [r['id'] for r in registry]
    if sorted(ids) != [f'C{i:02}' for i in range(1, 27)]:
        raise ValueError('expected exactly C01–C26; C27 is theory')
    revision = subprocess.check_output(['git', '-C', str(root), 'rev-parse', 'HEAD'], text=True).strip()
    dirty = bool(subprocess.check_output(['git', '-C', str(root), 'status', '--porcelain'], text=True).strip())
    rows = []
    for robot in sorted(registry, key=lambda r: r['id']):
        rel = Path(robot['directory']) / 'robot/model.sdf'
        try:
            row = audit_model(root / rel, robot['namespace'])
        except (OSError, ET.ParseError, ValueError, OverflowError) as exc:
            row = {'structural_issues': [str(exc)], 'runtime_status': 'not_assessed',
                   'physical_calibration': 'not_assessed'}
        rows.append(dict(row, id=robot['id'], path=rel.as_posix()))
    report = {'source_revision': revision, 'working_tree_dirty': dirty,
              'scope': 'original SDF structure only; not generated bundles or simulator runs',
              'models': rows}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, allow_nan=False) + '\n')
    return int(any(row['structural_issues'] for row in rows))


if __name__ == '__main__':
    raise SystemExit(main())
