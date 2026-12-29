import unittest

from validate_attempt_ledger import validate


def record(**changes):
    row = dict(scenario="C03", pair_id="p1", policy="classic", seed=1,
               attempt_id="a1", retry_of=None, source_sha="abc",
               environment_digest="env", map_id="map", config_digest="cfg",
               startup_status="ready", mission_status="success",
               termination_reason="goal", elapsed_s=1.0, raw_log_path="a1.log")
    row.update(changes)
    return row


class LedgerTests(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(validate([record()]), [])

    def test_empty(self):
        self.assertTrue(validate([]))

    def test_duplicate(self):
        self.assertTrue(validate([record(), record()]))

    def test_retry(self):
        self.assertEqual(validate([record(), record(attempt_id="a2", retry_of="a1")]), [])

    def test_retry_changed_seed(self):
        self.assertTrue(validate([record(), record(attempt_id="a2", retry_of="a1", seed=2)]))

    def test_missing_field(self):
        row = record()
        del row["raw_log_path"]
        self.assertTrue(validate([row]))

    def test_invalid_probability(self):
        self.assertTrue(validate([record(predicted_safe_set_connectivity=1.1)]))

    def test_invalid_return_type(self):
        self.assertTrue(validate([record(physical_return_completed=1)]))

    def test_nonfinite_elapsed(self):
        self.assertTrue(validate([record(elapsed_s=float("nan"))]))


if __name__ == "__main__":
    unittest.main()
