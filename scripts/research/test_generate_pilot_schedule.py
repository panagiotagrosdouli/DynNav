import unittest

from generate_pilot_schedule import schedule


class ScheduleTests(unittest.TestCase):
    def test_repeatable(self):
        self.assertEqual(schedule("C03", ["a", "b"]), schedule("C03", ["a", "b"]))

    def test_pairs(self):
        rows = schedule("C03", ["a", "b"])
        self.assertEqual(len(rows), 60)
        self.assertEqual(len({r["seed"] for r in rows}), 30)
        for a, b in zip(rows[::2], rows[1::2], strict=False):
            self.assertEqual(a["seed"], b["seed"])
            self.assertEqual(a["pair_id"], b["pair_id"])
            self.assertNotEqual(a["policy"], b["policy"])

    def test_order_balance(self):
        rows = schedule("C03", ["a", "b"])
        self.assertEqual(sum(r["policy"] == "a" for r in rows[::2]), 15)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            schedule("C03", ["a", "a"])
        with self.assertRaises(ValueError):
            schedule("C03", ["a", "b"], 0)


if __name__ == "__main__":
    unittest.main()
