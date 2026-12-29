import hashlib
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from audit_mrclam_official import audit_archive


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / 'fixture.zip'
        self.data = b'1 2 3\n'
        self.source = dict(path='Robot1_Odometry.dat', ascii_bytes=len(self.data),
                           git_blob=hashlib.sha1(b'blob ' + str(len(self.data)).encode() + b'\0' + self.data).hexdigest())

    def tearDown(self):
        self.tmp.cleanup()

    def status(self, entries):
        with ZipFile(self.path, 'w') as z:
            for path, data in entries:
                z.writestr(path, data)
        return audit_archive(self.path, [self.source])[0]['status']

    def test_exact(self):
        self.assertEqual(self.status([('nested/Robot1_Odometry.dat', self.data)]), 'exact_match')

    def test_missing(self):
        self.assertEqual(self.status([]), 'missing_or_ambiguous')

    def test_ambiguous(self):
        self.assertEqual(self.status([('a/Robot1_Odometry.dat', self.data), ('b/Robot1_Odometry.dat', self.data)]), 'missing_or_ambiguous')

    def test_size(self):
        self.assertEqual(self.status([('Robot1_Odometry.dat', self.data + b'\n')]), 'size_mismatch')

    def test_changed_bytes(self):
        self.assertEqual(self.status([('Robot1_Odometry.dat', b'1 3 2\n')]), 'byte_mismatch')


if __name__ == '__main__':
    unittest.main()
