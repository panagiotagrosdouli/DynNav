"""Small unit fixtures ONLY; never experimental or publication evidence."""
import hashlib
import importlib.util
from pathlib import Path
import tempfile
import unittest

MODULE = Path(__file__).resolve().parents[1] / "experiments/eval_navbot25_recorded.py"
spec = importlib.util.spec_from_file_location("navbot25_eval", MODULE)
ev = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ev)


class TestRecordedIDS(unittest.TestCase):
    def manifest(self, root):
        captures = []
        for i, split in enumerate(("development", "calibration", "evaluation", "evaluation")):
            name = f"fixture-{i}.csv"
            label = "anomalous" if i == 3 else "normal"
            rows = [",".join(ev.FEATURES + ("Label",))]
            for j in range(1, 25):
                values = [str((1000 if i == 3 else 0) + j + k * 2 + i)
                          for k in range(len(ev.FEATURES))]
                rows.append(",".join(values + [label]))
            raw = ("\n".join(rows) + "\n").encode()
            (root / name).write_bytes(raw)
            captures.append(dict(capture_id=str(i), path=name, split=split,
                                 sha256=hashlib.sha256(raw).hexdigest(),
                                 boundary_reference="unit fixture only", whole_capture=True))
        return dict(dataset_doi="10.5281/zenodo.18210878", version="unit fixture",
                    license="unit fixture", source_url="unit fixture",
                    boundary_evidence="unit fixture", partition_unit="original_complete_capture",
                    label_map={"normal": False, "anomalous": True}, captures=captures)

    def test_confusion_accounting(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            groups = ev.read_groups(self.manifest(root), root)
            report = ev.evaluate(groups)
            for model in report["models"].values():
                for capture in model["captures"]:
                    self.assertEqual(sum(capture[k] for k in ("tp", "fp", "tn", "fn")), 24)
                self.assertEqual(model["captures"][1]["recall"], 1.0)
            self.assertFalse(report["physical_mitigation_validated"])
            self.assertFalse(report["delay_available"])

    def test_reject_duplicate_capture(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            m = self.manifest(root)
            m["captures"][1]["capture_id"] = m["captures"][0]["capture_id"]
            with self.assertRaises(ValueError):
                ev.read_groups(m, root)

    def test_reject_hash_mismatch(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            m = self.manifest(root)
            (root / m["captures"][0]["path"]).write_text("tampered")
            with self.assertRaises(ValueError):
                ev.read_groups(m, root)

    def test_reject_nonbenign_calibration(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            m = self.manifest(root)
            m["captures"][3]["split"] = "calibration"
            with self.assertRaises(ValueError):
                ev.read_groups(m, root)

    def test_require_benign_holdout(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            m = self.manifest(root)
            del m["captures"][2]
            with self.assertRaises(ValueError):
                ev.evaluate(ev.read_groups(m, root))

    def test_reject_duplicate_bytes_under_other_id(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            m = self.manifest(root)
            a, b = m["captures"][:2]
            (root / b["path"]).write_bytes((root / a["path"]).read_bytes())
            b["sha256"] = a["sha256"]
            with self.assertRaises(ValueError):
                ev.read_groups(m, root)

    def test_mixed_capture_is_not_a_benign_holdout(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            m = self.manifest(root)
            groups = ev.read_groups(m, root)
            values, _ = groups[2]["rows"][0]
            groups[2]["rows"][0] = (values, True)
            with self.assertRaises(ValueError):
                ev.evaluate(groups)

    def test_quantile_tie(self):
        self.assertEqual(ev.threshold(list(range(20))), 18)
        self.assertFalse(18 > ev.threshold(list(range(20))))

    def test_zero_mad_rejected(self):
        with self.assertRaises(ValueError):
            ev.fit([(1, 2, 3, 4, 5)] * 24)


if __name__ == "__main__":
    unittest.main()
