"""Synthetic unit fixtures only, never dataset evidence."""
import unittest

import numpy as np
from history_core import examples, fit_predict, scores


class HistoryTests(unittest.TestCase):
    def test_unknown_and_gaps_excluded(self):
        windows={0:(np.array([[1,0,-1,0,1]]),5),
                 1:(np.array([[0,0,0,1,0]]),5),
                 2:(np.array([[1,0,0,0,-1]]),5)}
        self.assertEqual(examples(windows).tolist(),[[1,0,1,1],[1,1,0,0]])
        windows[2]=(windows[2][0],3)
        self.assertEqual(len(examples(windows)),0)

    def test_prediction_independent_of_test_labels(self):
        train=np.array([[i,0,i%2,i%2] for i in range(100)],dtype=int)
        test=np.array([[101,0,0,0],[101,0,1,1],[101,1,1,1]],dtype=int)
        a,_=fit_predict(train,test,2)
        flipped=test.copy()
        flipped[:,3]=1-flipped[:,3]
        b,_=fit_predict(train,flipped,2)
        for k in a:
            np.testing.assert_array_equal(a[k],b[k])
        self.assertGreater(a["cell_and_history"][1],a["cell_and_history"][0])
        self.assertAlmostEqual(a["cell_only"][0],a["cell_only"][1])
        self.assertAlmostEqual(a["cell_and_history"][2],a["cell_only"][2])
        self.assertLess(scores(test[:2,3],a["cell_and_history"][:2])["brier"],
                        scores(test[:2,3],a["cell_only"][:2])["brier"])

    def test_bad_labels_rejected(self):
        with self.assertRaises(ValueError):
            fit_predict(np.array([[0,0,1,-1]]),np.array([[1,0,0,1]]),1)


if __name__=="__main__":
    unittest.main()
