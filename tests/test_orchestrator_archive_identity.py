import hashlib
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import zipfile
from orchestrator import worker as w

class ArchiveIdentity(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.archive = self.root / 'archive.zip'
        self.other = self.root / 'replacement.zip'
        for path, data in ((self.archive, b'original'), (self.other, b'replacement')):
            with zipfile.ZipFile(path, 'w') as z:
                z.writestr('evidence.txt', data)
        self.payload = {'path': 'archive.zip', 'sha256': hashlib.sha256(self.archive.read_bytes()).hexdigest()}

    def test_path_replaced_after_first_hash(self):
        original = w.digest
        calls = 0
        def swap(stream, **options):
            nonlocal calls
            result = original(stream, **options)
            calls += 1
            if calls == 1:
                os.replace(self.other, self.archive)
            return result
        with patch.object(w, 'digest', swap):
            result = w.archive_audit(self.root, self.payload)
        self.assertEqual(result['members']['evidence.txt'], hashlib.sha256(b'original').hexdigest())
        self.assertEqual(result['sha256'], self.payload['sha256'])

    def test_inplace_mutation_after_first_hash(self):
        original = w.digest
        calls = 0
        def mutate(stream, **options):
            nonlocal calls
            result = original(stream, **options)
            calls += 1
            if calls == 1:
                self.archive.write_bytes(self.other.read_bytes())
            return result
        with patch.object(w, 'digest', mutate), self.assertRaisesRegex(ValueError, 'Archive changed during audit'):
            w.archive_audit(self.root, self.payload)

    def test_stable_input(self):
        result = w.archive_audit(self.root, self.payload)
        self.assertEqual(result['sha256'], self.payload['sha256'])
        self.assertEqual(result['members']['evidence.txt'], hashlib.sha256(b'original').hexdigest())

if __name__ == '__main__':
    unittest.main()
