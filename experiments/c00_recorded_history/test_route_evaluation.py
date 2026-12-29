"""Synthetic contract fixtures only."""
import unittest

import numpy as np
from route_evaluation import choose_query, evaluate_routes, future_diagnostic


class RouteTests(unittest.TestCase):
    def test_future_cannot_change_planned_paths(self):
        previous=np.array([[0,1,0],[0,0,0],[0,0,0]])
        current=np.zeros((3,3),dtype=int)
        train=np.array([[i,i%9,i%2,i%2] for i in range(100)],dtype=int)
        a=evaluate_routes(train,{0:(previous,5),1:(current,5),2:(current,5)})
        b=evaluate_routes(train,{0:(previous,5),1:(current,5),2:(np.ones_like(current),5)})
        self.assertTrue(a["passed"])
        self.assertTrue(b["passed"])
        for method in a["queries"][0]["methods"]:
            self.assertEqual(a["queries"][0]["methods"][method]["path"],b["queries"][0]["methods"][method]["path"])

    def test_unknown_not_blocked_truth(self):
        row=future_diagnostic(np.array([[0,-1,0]]),[(0,0),(1,0),(2,0)],(0,0),(2,0))
        self.assertFalse(row["return_known_free"])
        self.assertTrue(row["return_possible_in_observed_grid"])
        self.assertEqual(row["unknown"],1)

    def test_empty_query(self):
        self.assertIsNone(choose_query(np.full((3,3),-1),np.zeros((3,3))))
