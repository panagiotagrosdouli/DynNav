"""Synthetic negative and positive worker contract tests (not simulator evidence)."""
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile
import zlib

import agent11_orchestrator_worker as w


def record(op, body):
    return struct.pack('<BQ', op, len(body)) + body


def string(value):
    value = value.encode()
    return struct.pack('<I', len(value)) + value


def mcap(compression='', channel=1, crc=None):
    header = record(1, string('ros2') + string('fixture'))
    ch = record(4, struct.pack('<HH', 1, 0) + string('/odom') + string('cdr') + b'\0' * 4)
    msg = record(5, struct.pack('<HIQQ', channel, 0, 1, 1) + b'fixture')
    payload = ch + msg
    crc = zlib.crc32(payload) if crc is None else crc
    chunk = record(6, struct.pack('<QQQI', 1, 1, len(payload), crc) + string(compression)
                   + struct.pack('<Q', len(payload)) + payload)
    return w.MAGIC + header + chunk + record(15, b'\0' * 4) + record(2, b'\0' * 20) + w.MAGIC


class WorkerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.path = self.root / 'artifact.zip'
        self.task = dict(task_id='fixture', kind=w.KIND, archive=self.path.name,
                         archive_sha256='0' * 64, source_revision='a' * 40,
                         run_id='123', artifact_id=456, contribution='C03')

    def archive(self, passed=False, bag_bytes=None, change=None):
        data = mcap() if bag_bytes is None else bag_bytes
        rc = 0 if passed else 1
        files = {'source_revision.txt': self.task['source_revision'].encode(),
                 'bag/bag_0.mcap': data, 'bag/metadata.yaml': b'fixture',
                 'mission.mp4': b'fixture-video', 'preview.gif': b'fixture-gif',
                 'video_metadata.json': b'{}', 'windows.txt': b'fixture'}
        files['recording.json'] = json.dumps(dict(passed=passed, mission_returncode=rc,
            physical_robot_trials=0, bag=dict(message_count=1, topic_counts={'/odom': 1},
            mcap_sha256={'bag_0.mcap': w.digest(data)}, metadata_sha256=w.digest(files['bag/metadata.yaml'])))).encode()
        files['mission/mission.json'] = json.dumps(dict(id='C03', passed=passed, physical_robot_trials=0)).encode()
        files['video_evidence.json'] = json.dumps(dict(contribution='C03', source_revision=self.task['source_revision'],
            run_id='123', experiment_exit_code=rc, physical_robot_trials=0,
            sha256={k: w.digest(files[k]) for k in ('mission.mp4', 'preview.gif', 'video_metadata.json', 'windows.txt')})).encode()
        if change:
            change(files)
        with zipfile.ZipFile(self.path, 'w', compression=zipfile.ZIP_DEFLATED) as z:
            for k, v in files.items():
                z.writestr(k, v)
        self.task['archive_sha256'] = w.digest(self.path.read_bytes())

    def inspect(self):
        return w.inspect(self.task, self.root)

    def test_failed_mission_retained(self):
        self.archive()
        receipt = self.inspect()
        self.assertEqual(receipt['integrity_status'], 'verified')
        self.assertIs(receipt['reported_mission_passed'], False)
        self.assertEqual(receipt['message_count'], 1)
        self.assertEqual(receipt['mcap_chunks_with_verified_crc'], 1)
        self.assertEqual(receipt['scientific_validation'], 'not_assessed')

    def test_pass_report_not_science_validation(self):
        self.archive(passed=True)
        receipt = self.inspect()
        self.assertIs(receipt['reported_mission_passed'], True)
        self.assertEqual(receipt['physical_validation'], 'not_assessed')

    def test_wrong_archive_hash(self):
        self.archive()
        self.task['archive_sha256'] = '0' * 64
        with self.assertRaisesRegex(w.AuditError, 'SHA-256 mismatch'):
            self.inspect()

    def test_wrong_source(self):
        self.archive()
        self.task['source_revision'] = 'b' * 40
        with self.assertRaisesRegex(w.AuditError, 'source revision mismatch'):
            self.inspect()

    def test_wrong_run(self):
        self.archive()
        self.task['run_id'] = '124'
        with self.assertRaisesRegex(w.AuditError, 'provenance mismatch'):
            self.inspect()

    def test_path_escape(self):
        self.task['archive'] = '../artifact.zip'
        with self.assertRaisesRegex(w.AuditError, 'basename'):
            self.inspect()

    def test_unsafe_zip_member(self):
        self.archive(change=lambda f: f.update({'../bad': b'x'}))
        with self.assertRaisesRegex(w.AuditError, 'unsafe ZIP member'):
            self.inspect()

    def test_size_cap(self):
        self.archive()
        with patch.object(w, 'MAX_EXPANDED', 1), self.assertRaisesRegex(w.AuditError, 'expanded size'):
            self.inspect()

    def test_video_hash_mismatch(self):
        self.archive(change=lambda f: f.update({'mission.mp4': b'changed'}))
        with self.assertRaisesRegex(w.AuditError, 'video file hash mismatch'):
            self.inspect()

    def test_mcap_truncated(self):
        self.archive(bag_bytes=mcap()[:-1])
        with self.assertRaisesRegex(w.AuditError, 'magic'):
            self.inspect()

    def test_mcap_crc_mismatch(self):
        self.archive(bag_bytes=mcap(crc=1))
        with self.assertRaisesRegex(w.AuditError, 'chunk CRC'):
            self.inspect()

    def test_undefined_channel(self):
        self.archive(bag_bytes=mcap(channel=2))
        with self.assertRaisesRegex(w.AuditError, 'undefined channel'):
            self.inspect()

    def test_unsupported_compression(self):
        self.archive(bag_bytes=mcap(compression='zstd'))
        with self.assertRaises(w.Unsupported):
            self.inspect()

    def test_mission_status_contradiction(self):
        self.archive(change=lambda f: f.update({'mission/mission.json': b'{"id":"C03","passed":true,"physical_robot_trials":0}'}))
        with self.assertRaisesRegex(w.AuditError, 'contradictory mission status'):
            self.inspect()

    def test_duplicate_json_key(self):
        with self.assertRaisesRegex(w.AuditError, 'duplicate JSON key'):
            w.strict_json(b'{"a":1,"a":2}')

    def test_nonfinite_json_numeric_overflow(self):
        for value in (b'1e309', b'-1e309', b'{"nested":[1e999]}',
                      b'{"value":NaN}', b'Infinity', b'-Infinity'):
            with self.subTest(value=value):
                with self.assertRaisesRegex(w.AuditError, 'nonfinite JSON value'):
                    w.strict_json(value)
        for value in (b'1e308', b'-1e308', b'1e-300',
                      b'{"x":[0,1.25,true,null]}',
                      b'{"x":123456789012345678901234567890}'):
            with self.subTest(value=value):
                self.assertEqual(w.strict_json(value), json.loads(value))

    def test_archive_numeric_overflow_rejected(self):
        self.archive(change=lambda f: f.update({
            'mission/mission.json':
            b'{"id":"C03","passed":false,"physical_robot_trials":0,"extra":1e309}'
        }))
        with self.assertRaisesRegex(w.AuditError, 'nonfinite JSON value'):
            self.inspect()

    def test_boolean_artifact_id(self):
        self.task['artifact_id'] = True
        with self.assertRaisesRegex(w.AuditError, 'artifact ID'):
            self.inspect()

    def test_cli_rejected_and_unsupported_exit_codes(self):
        task_file = self.root / 'task.json'
        for compression, expected in [('', 2), ('zstd', 3)]:
            self.archive(bag_bytes=mcap(compression=compression))
            if expected == 2:
                self.task['archive_sha256'] = '0' * 64
            task_file.write_text(json.dumps(self.task))
            result = subprocess.run([sys.executable, w.__file__, '--input-root', str(self.root),
                                     '--task', str(task_file)], capture_output=True, text=True, timeout=5)
            self.assertEqual(result.returncode, expected, result.stderr)
            self.assertEqual(json.loads(result.stdout)['integrity_status'], 'rejected' if expected == 2 else 'unsupported')


if __name__ == '__main__':
    unittest.main()
