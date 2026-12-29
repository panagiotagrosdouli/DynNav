"""Unit fixtures only; not real dataset evidence."""
import unittest

import numpy as np
from eval_cross_session_route_risk import aggregate, fit_history, plan_window, score_path


class RouteRiskTests(unittest.TestCase):
    def test_unknown_not_free(self):
        r=score_path([[0,0],[1,0],[2,0],[3,0]],np.array([[0,0,1,-1]]))
        self.assertEqual((r["free"],r["occupied"],r["unknown"]),(1,1,1))
        self.assertAlmostEqual(r["occupied_fraction_lower"],1/3)
        self.assertAlmostEqual(r["occupied_fraction_upper"],2/3)

    def test_fit_and_plan_without_future_observations(self):
        train=np.array([[i,0,i%2,i%2] for i in range(120)],dtype=int)
        model=fit_history(train)
        current=np.zeros((12,12),dtype=int)
        previous=np.zeros_like(current)
        previous[:,4:8]=1
        rows,reason=plan_window(current,previous,model,1)
        self.assertIsNone(reason)
        self.assertEqual(len(rows),8)
        later=np.full_like(current,-1)
        for q in rows:
            for m in q["methods"].values():
                m["later"]=score_path(m["path"],later)
        for m in aggregate(rows).values():
            self.assertEqual(m["occupied_fraction_lower"],0)
            self.assertEqual(m["occupied_fraction_upper"],1)
        self.assertGreater(model["history_probability"][1],model["history_probability"][0])

    def test_bad_support(self):
        with self.assertRaises(ValueError):
            fit_history(np.zeros((120,4),dtype=int))


if __name__=="__main__":
    unittest.main()
