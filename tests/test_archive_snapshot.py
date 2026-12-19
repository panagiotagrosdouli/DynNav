"""Deterministic archive identity checks; no timing-sensitive thread races."""
import hashlib
import io
import os
import tempfile
import unittest
import warnings
import zipfile
from pathlib import Path
from unittest.mock import patch

from orchestrator import worker


class ArchiveSnapshot(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.path = self.root / "evidence.zip"
        self.original = self.make_zip(b"original" * 4096)
        self.changed = self.make_zip(b"modified" * 4096)
        # Mutate the same inode, with unchanged length.
        self.assertEqual(len(self.original), len(self.changed))
        self.path.write_bytes(self.original)
        self.payload = {
            "path": self.path.name,
            "sha256": hashlib.sha256(self.original).hexdigest(),
        }

    @staticmethod
    def make_zip(content):
        stream = io.BytesIO()
        with zipfile.ZipFile(stream, "w") as archive:
            archive.writestr("evidence.txt", content)
        return stream.getvalue()

    def test_update_then_revert_during_zip_parse(self):
        original_zip = zipfile.ZipFile
        source = self.path
        replaced = self.changed
        restored = self.original
        inode = source.stat().st_ino

        class ReplacingZip(original_zip):
            def __init__(self, file, *args, **kwargs):
                source.write_bytes(replaced)
                super().__init__(file, *args, **kwargs)

            def __exit__(self, *args):
                try:
                    return super().__exit__(*args)
                finally:
                    source.write_bytes(restored)

        with patch.object(worker.zipfile, "ZipFile", ReplacingZip):
            receipt = worker.archive_audit(self.root, self.payload)
        self.assertEqual(source.stat().st_ino, inode)
        self.assertEqual(source.read_bytes(), restored)
        self.assertEqual(receipt["sha256"], self.payload["sha256"])
        self.assertEqual(receipt["members"], {
            "evidence.txt": hashlib.sha256(b"original" * 4096).hexdigest()
        })

    def test_stable_and_mismatched_hash(self):
        self.assertEqual(worker.archive_audit(self.root, self.payload)["members"], {
            "evidence.txt": hashlib.sha256(b"original" * 4096).hexdigest()
        })
        self.path.write_bytes(self.changed)
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            worker.archive_audit(self.root, self.payload)


    def test_persistent_source_change_rejected_and_snapshot_removed(self):
        real_zip = zipfile.ZipFile
        source = self.path
        replaced = self.changed
        workspace = self.root / "private"
        workspace.mkdir()

        class ReplacingZip(real_zip):
            def __exit__(self, *args):
                try:
                    return super().__exit__(*args)
                finally:
                    source.write_bytes(replaced)

        with patch.object(worker.zipfile, "ZipFile", ReplacingZip):
            with self.assertRaisesRegex(ValueError, "Archive changed during audit"):
                worker.archive_audit(self.root, self.payload, workspace)
        self.assertEqual(list(workspace.iterdir()), [])

    def test_source_growth_after_initial_stat_rejected(self):
        original_stat = os.fstat
        inode = self.path.stat().st_ino
        changed = False

        def growing_stat(fd):
            nonlocal changed
            info = original_stat(fd)
            if info.st_ino == inode and not changed:
                changed = True
                with self.path.open("ab") as output:
                    output.write(b"!" * 4096)
            return info

        with patch.object(worker, "ARCHIVE_SIZE_LIMIT", len(self.original)), \
                patch.object(worker.os, "fstat", growing_stat):
            with self.assertRaisesRegex(ValueError, "Archive exceeds local resource cap"):
                worker.archive_audit(self.root, self.payload)
        self.assertTrue(changed)

    def test_decompressed_size_limit_preserved(self):
        stream = io.BytesIO()
        with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("large.txt", b"a" * 8192)
        data = stream.getvalue()
        self.assertLess(len(data), 512)
        self.path.write_bytes(data)
        self.payload["sha256"] = hashlib.sha256(data).hexdigest()
        with patch.object(worker, "ARCHIVE_SIZE_LIMIT", 512):
            with self.assertRaisesRegex(ValueError, "Archive exceeds local resource cap"):
                worker.archive_audit(self.root, self.payload)

    def test_duplicate_and_invalid_crc_rejected(self):
        stream = io.BytesIO()
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            with zipfile.ZipFile(stream, "w") as archive:
                archive.writestr("dup", b"first")
                archive.writestr("dup", b"second")
        data = stream.getvalue()
        self.path.write_bytes(data)
        self.payload["sha256"] = hashlib.sha256(data).hexdigest()
        with self.assertRaisesRegex(ValueError, "Duplicate ZIP members"):
            worker.archive_audit(self.root, self.payload)

        corrupted = self.original.replace(b"original", b"modified", 1)
        self.assertNotEqual(corrupted, self.original)
        self.path.write_bytes(corrupted)
        self.payload["sha256"] = hashlib.sha256(corrupted).hexdigest()
        with self.assertRaisesRegex(zipfile.BadZipFile, "Bad CRC"):
            worker.archive_audit(self.root, self.payload)


if __name__ == "__main__":
    unittest.main()
