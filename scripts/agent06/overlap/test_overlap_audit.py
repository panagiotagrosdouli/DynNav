import unittest

from overlap_audit import PLANNERS, group_rows, partition, summarize


def fixture():
    return [{'scenario': 'frozen_00', 'seed': '0', 'planner': p,
             'return_infeasible': 'True' if p == 'history_exact' else 'False',
             'path_length': '2' if p == 'history_exact' else '1'} for p in sorted(PLANNERS)]


class OverlapTests(unittest.TestCase):
    def test_duplicates(self):
        rows = fixture()
        with self.assertRaises(ValueError):
            group_rows(rows + rows[:1], 1, 1)

    def test_missing_planner(self):
        with self.assertRaises(ValueError):
            group_rows(fixture()[:-1], 1, 1)

    def test_invalid_binary(self):
        rows = fixture()
        rows[0]['return_infeasible'] = 'unknown'
        with self.assertRaises(ValueError):
            group_rows(rows, 1, 1)

    def test_conflict(self):
        a = group_rows(fixture(), 1, 1)
        rows = fixture()
        rows[0]['path_length'] = '3'
        b = group_rows(rows, 1, 1)
        with self.assertRaises(ValueError):
            partition(a, b)

    def test_partition(self):
        self.assertEqual(partition({'a': 1, 'b': 2}, {'a': 1, 'c': 3}),
                         ({'a'}, {'b'}, {'c'}))

    def test_unfavorable_pair_preserved(self):
        data = group_rows(fixture(), 1, 1)
        result = summarize(data, set(data), reps=100)
        self.assertEqual(result['history_only_infeasible'], 1)
        self.assertEqual(result['scenario_macro_risk_difference'], 1)
        self.assertEqual(result['scenario_bootstrap_95'], [1, 1])
        self.assertEqual(result['scenario_macro_path_length_difference'], 1)
        self.assertEqual(result['scenario_worsened'], 1)


if __name__ == '__main__':
    unittest.main()
