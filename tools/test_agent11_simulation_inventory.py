"""Synthetic unit/CLI regression tests; no ROS or physical evidence."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

from agent11_simulation_inventory import audit_model

SCRIPT = Path(__file__).with_name('agent11_simulation_inventory.py').resolve()


def fixture(name='c01'):
    root = ET.Element('sdf', version='1.9')
    model = ET.SubElement(root, 'model', name=name)
    for link_name in ('base_link', 'left_wheel', 'right_wheel'):
        link = ET.SubElement(model, 'link', name=link_name)
        for kind in ('visual', 'collision'):
            ET.SubElement(ET.SubElement(ET.SubElement(link, kind), 'geometry'), 'box')
        inertial = ET.SubElement(link, 'inertial')
        ET.SubElement(inertial, 'mass').text = '1'
        inertia = ET.SubElement(inertial, 'inertia')
        for key in ('ixx', 'iyy', 'izz', 'ixy', 'ixz', 'iyz'):
            ET.SubElement(inertia, key).text = '1' if key in ('ixx', 'iyy', 'izz') else '0'
    for side in ('left', 'right'):
        joint = ET.SubElement(model, 'joint', name=f'{side}_joint')
        ET.SubElement(joint, 'parent').text = 'base_link'
        ET.SubElement(joint, 'child').text = f'{side}_wheel'
    drive = ET.SubElement(model, 'plugin', name='gz::sim::systems::DiffDrive')
    for key, value in (('left_joint', 'left_joint'), ('right_joint', 'right_joint'),
                       ('wheel_radius', '0.1'), ('wheel_separation', '0.3')):
        ET.SubElement(drive, key).text = value
    sensor = ET.SubElement(model.find('link'), 'sensor', type='imu')
    ET.SubElement(sensor, 'noise')
    return root


class ModelAuditTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'model.sdf'

    def audit(self, root, name='c01'):
        self.path.write_bytes(ET.tostring(root))
        return audit_model(self.path, name)

    def test_valid_fixture(self):
        row = self.audit(fixture())
        self.assertEqual(row['structural_issues'], [])
        self.assertEqual(row['declared_total_link_mass_kg'], 3)
        self.assertEqual(row['sensor_noise_blocks'], 1)
        self.assertEqual(row['sdf_sha256'], hashlib.sha256(self.path.read_bytes()).hexdigest())
        self.assertEqual(row['runtime_status'], 'not_assessed')
        self.assertEqual(row['physical_calibration'], 'not_assessed')

    def test_invalid_mass(self):
        for value in ('0', '-1', 'nan', 'inf', 'bad'):
            with self.subTest(value=value):
                root = fixture()
                root.find('.//mass').text = value
                self.assertTrue(self.audit(root)['structural_issues'])

    def test_indefinite_inertia(self):
        root = fixture()
        root.find('.//ixy').text = '2'
        self.assertTrue(self.audit(root)['structural_issues'])

    def test_unresolved_drive_joint(self):
        root = fixture()
        root.find('.//plugin/left_joint').text = 'missing'
        self.assertIn('DiffDrive: unresolved left_joint', self.audit(root)['structural_issues'])

    def test_missing_collision(self):
        root = fixture()
        link = root.find('.//link')
        link.remove(link.find('collision'))
        self.assertIn('base_link: missing collision geometry', self.audit(root)['structural_issues'])

    def test_wrong_name(self):
        self.assertIn('unexpected model name', self.audit(fixture(), 'c02')['structural_issues'])

    def test_unresolved_endpoint(self):
        root = fixture()
        root.find('.//joint/child').text = 'missing'
        self.assertIn('left_joint: unresolved joint endpoint', self.audit(root)['structural_issues'])

    def test_nonpositive_wheel_radius(self):
        root = fixture()
        root.find('.//wheel_radius').text = '0'
        self.assertIn('DiffDrive: invalid wheel_radius', self.audit(root)['structural_issues'])

    def test_non_sdf_root(self):
        root = fixture()
        root.tag = 'not_sdf'
        with self.assertRaises(ValueError):
            self.audit(root)

    def test_impossible_principal_moments(self):
        root = fixture()
        root.find('.//izz').text = '3'
        self.assertIn('base_link: inertia violates principal-moment triangle inequalities',
                      self.audit(root)['structural_issues'])

    def test_rotated_impossible_inertia(self):
        root = fixture()
        root.find('.//ixx').text = '2'
        root.find('.//iyy').text = '2'
        root.find('.//ixy').text = '1.1'
        self.assertTrue(any('triangle' in issue for issue in self.audit(root)['structural_issues']))

    def test_degenerate_triangle_boundary(self):
        root = fixture()
        root.find('.//izz').text = '2'
        self.assertEqual(self.audit(root)['structural_issues'], [])

    def test_duplicate_drive_joint(self):
        root = fixture()
        root.find('.//plugin/right_joint').text = 'left_joint'
        self.assertIn('DiffDrive: left and right joints must be distinct',
                      self.audit(root)['structural_issues'])

    def test_self_loop(self):
        root = fixture()
        root.find('.//joint/child').text = 'base_link'
        self.assertTrue(any('joint graph' in issue for issue in self.audit(root)['structural_issues']))

    def test_disconnected_cycle(self):
        root = fixture()
        model = root.find('model')
        model.find("joint[@name='left_joint']/parent").text = 'right_wheel'
        model.find("joint[@name='right_joint']/parent").text = 'left_wheel'
        self.assertTrue(any('joint graph' in issue for issue in self.audit(root)['structural_issues']))

    def test_disconnected_link(self):
        root = fixture()
        model = root.find('model')
        model.remove(model.find("joint[@name='right_joint']"))
        self.assertTrue(any('joint graph' in issue for issue in self.audit(root)['structural_issues']))

    def test_multiple_models(self):
        root = fixture()
        root.append(fixture().find('model'))
        with self.assertRaises(ValueError):
            self.audit(root)


class CliTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / 'repo'
        self.root.mkdir()
        self.out = self.root.parent / 'report.json'
        robots = []
        for i in range(1, 27):
            rid = f'C{i:02}'
            name = rid.lower()
            directory = f'contributions/{rid}'
            path = self.root / directory / 'robot/model.sdf'
            path.parent.mkdir(parents=True)
            path.write_bytes(ET.tostring(fixture(name)))
            robots.append(dict(id=rid, namespace=name, directory=directory))
        self.registry = self.root / 'configs/contributions/robot_fleet.json'
        self.registry.parent.mkdir(parents=True)
        self.registry.write_text(json.dumps({'robots': robots}))
        self.git('init', '-q')
        self.git('add', '.')
        self.git('-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid', 'commit', '-qm', 'Synthetic fixtures')

    def git(self, *args):
        return subprocess.check_output(['git', '-C', str(self.root), *args], text=True).strip()

    def run_cli(self):
        return subprocess.run([sys.executable, str(SCRIPT), '--root', str(self.root), '--out', str(self.out)], capture_output=True, text=True)

    def test_clean_fleet_report(self):
        result = self.run_cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(self.out.read_text())
        self.assertEqual(report['source_revision'], self.git('rev-parse', 'HEAD'))
        self.assertFalse(report['working_tree_dirty'])
        self.assertEqual([r['id'] for r in report['models']], [f'C{i:02}' for i in range(1, 27)])
        self.assertTrue(all(not r['structural_issues'] for r in report['models']))

    def test_missing_and_malformed_models_are_retained(self):
        (self.root / 'contributions/C03/robot/model.sdf').unlink()
        (self.root / 'contributions/C07/robot/model.sdf').write_text('<broken>')
        result = self.run_cli()
        self.assertEqual(result.returncode, 1, result.stderr)
        report = json.loads(self.out.read_text())
        self.assertTrue(report['working_tree_dirty'])
        self.assertEqual(len(report['models']), 26)
        self.assertEqual([r['id'] for r in report['models'] if r['structural_issues']], ['C03', 'C07'])

    def test_duplicate_registry_id_fails(self):
        registry = json.loads(self.registry.read_text())
        registry['robots'][1]['id'] = 'C01'
        self.registry.write_text(json.dumps(registry))
        result = self.run_cli()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('expected exactly C01', result.stderr)
        self.assertFalse(self.out.exists())


if __name__ == '__main__':
    unittest.main()
