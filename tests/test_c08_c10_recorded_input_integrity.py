"""Synthetic regression fixtures only; authentic replays remain separate."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def load(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


navbot = load("navbot_integrity", "scripts/authentic_late/navbot_recorded.py")
ewap = load("ewap_integrity", "contributions/10_human_language_ethics/experiments/eval_recorded_ewap.py")


class NavbotInputs(unittest.TestCase):
    def test_missing_and_blank_labels_rejected(self):
        for label in (None, "   "):
            with self.subTest(label=label), tempfile.TemporaryDirectory() as d:
                path = Path(d) / "flows.csv"
                pd.DataFrame([{**dict.fromkeys(navbot.FEATURES, 1), "Label": label}]).to_csv(path, index=False)
                with self.assertRaisesRegex(ValueError, "scenario labels"):
                    navbot.evaluate(path)

    def test_valid_label_fixture_still_scores(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "flows.csv"
            rows = [{**dict.fromkeys(navbot.FEATURES, i + 1), "Label": "Normal"} for i in range(120)]
            rows.append({**dict.fromkeys(navbot.FEATURES, 1000), "Label": "scenario"})
            pd.DataFrame(rows).to_csv(path, index=False)
            result = navbot.evaluate(path)
            self.assertEqual(result["normal_heldout"], 30)
            self.assertEqual(result["valid_rows"], 121)
            for model in result["models"].values():
                self.assertEqual(sum(model[k] for k in ("tp", "fp", "tn", "fn")), 31)


class EwapInputs(unittest.TestCase):
    def test_invalid_steps(self):
        for step in (0, -1, 0.5, True):
            with self.subTest(step=step), self.assertRaisesRegex(ValueError, "Frame step"):
                ewap.analyze(b"", step)

    def test_boolean_cannot_match_reference_number(self):
        for expected in (1, 1.0):
            with self.subTest(expected=expected), self.assertRaises(AssertionError):
                ewap.compare(True, expected)

    def test_valid_two_track_replay(self):
        raw = b"\n".join(f"{t} {i} {t + i * 2} 0 0 0 0 0".encode()
                         for t in (0, 1, 2) for i in (1, 2))
        result = ewap.analyze(raw, 1)
        self.assertEqual(result["scored_track_frames"], 2)
        self.assertEqual(result["models"]["constant_velocity"]["position_mae_m"], 0)
        self.assertEqual(result["models"]["stationary"]["position_mae_m"], 1)


if __name__ == "__main__":
    unittest.main()
