import unittest

from causal_history import CausalHistory


class CausalHistoryTest(unittest.TestCase):
    def test_future_header_does_not_mask_prior(self):
        h = CausalHistory(100, 200)
        prior = (900, 920, "prior")
        h.add(prior)
        h.add((990, 1010, "future"))
        self.assertEqual(h.select(1000, 1000), (prior, "accepted"))

    def test_out_of_order_headers_use_latest_eligible(self):
        h = CausalHistory(100, 200)
        best = (920, 980, "best")
        h.add(best)
        h.add((950, 930, "older header"))
        self.assertEqual(h.select(1000, 1000), (best, "accepted"))

    def test_exact_boundaries(self):
        h = CausalHistory(100, 200)
        row = (800, 900, "boundary")
        h.add(row)
        self.assertEqual(h.select(1000, 1000), (row, "accepted"))
        self.assertEqual(h.select(1001, 1000), (None, "no_recent_bag_record"))

    def test_future_only_is_rejected(self):
        h = CausalHistory(100, 200)
        h.add((950, 1001, "future"))
        self.assertEqual(h.select(1000, 1000), (None, "all_recent_headers_future"))

    def test_stale_header_is_rejected(self):
        h = CausalHistory(100, 200)
        h.add((999, 899, "stale"))
        self.assertEqual(h.select(1000, 1000), (None, "no_eligible_prior_header"))

    def test_no_future_bag_record(self):
        h = CausalHistory(100, 200)
        h.add((1001, 990, "future receipt"))
        with self.assertRaises(ValueError):
            h.select(1000, 1000)

    def test_latest_receipt_breaks_header_tie(self):
        h = CausalHistory(100, 200)
        h.add((900, 990, "old"))
        row = (950, 990, "new")
        h.add(row)
        self.assertEqual(h.select(1000, 1000), (row, "accepted"))

    def test_same_time_records_use_last_observed(self):
        h = CausalHistory(100, 200)
        h.add((950, 990, "old"))
        row = (950, 990, "new")
        h.add(row)
        self.assertEqual(h.select(1000, 1000), (row, "accepted"))

    def test_invalid_bounds_and_stamps(self):
        for bad in (False, 0, -1, 1.5):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                CausalHistory(bad, 200)
        h = CausalHistory(100, 200)
        with self.assertRaises(ValueError):
            h.add((10, True, "invalid"))
        with self.assertRaises(ValueError):
            h.select(11, -1)

    def test_history_pruned(self):
        h = CausalHistory(100, 200)
        for i in range(1000):
            h.add((i, i, i))
        self.assertEqual(len(h.rows), 201)
        self.assertEqual(h.select(1000, 1000)[0], (999, 999, 999))


if __name__ == "__main__":
    unittest.main()
