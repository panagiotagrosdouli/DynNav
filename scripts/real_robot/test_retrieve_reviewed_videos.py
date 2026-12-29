import tempfile
import unittest
import zipfile
from pathlib import Path

from retrieve_reviewed_videos import REQUIRED, extract


class ExtractTest(unittest.TestCase):
    def test_only_evidence_members(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            with zipfile.ZipFile(p/"source.zip","w") as z:
                for name in REQUIRED:z.writestr(name,b"fixture")
                z.writestr("../escape.py",b"not executed")
                z.writestr("run.sh",b"not executed")
            extract(p/"source.zip",p/"out")
            self.assertEqual({f.name for f in (p/"out").iterdir()},REQUIRED)
            self.assertFalse((p/"escape.py").exists())
    def test_missing_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            with zipfile.ZipFile(p/"source.zip","w") as z:z.writestr("preview.gif",b"fixture")
            with self.assertRaises(ValueError):extract(p/"source.zip",p/"out")
            self.assertFalse((p/"out").exists())
