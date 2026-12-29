import json
import unittest

from mission_execution_contract import validate_proposal

GRAPH = {"start": {"hall"}, "hall": {"start", "lab"}, "lab": {"hall"}}


def step(label="hall", priority=1, action="navigate", duration_s=0):
    return dict(label=label, priority=priority, action=action, duration_s=duration_s)


def validate(steps, confidence=.9, **kwargs):
    return validate_proposal(json.dumps(dict(confidence=confidence, waypoints=steps)),
                             approved_graph=GRAPH, start_zone="start", **kwargs)


class MissionContractTests(unittest.TestCase):
    def test_valid_plan_without_actuation(self):
        result = validate([step(), step("lab", 2, "inspect", 5), step("lab", 3, "wait", 2)])
        self.assertEqual(result.final_zone, "lab")
        self.assertEqual(result.dwell_budget_s, 7)
        self.assertFalse(result.actuation_authorized)

    def test_directed_transition(self):
        with self.assertRaisesRegex(ValueError, "Transition"):
            validate([step("lab")])

    def test_unknown_zone(self):
        with self.assertRaisesRegex(ValueError, "Unknown"):
            validate([step("LAB")])

    def test_reject_wait_at_other_zone(self):
        with self.assertRaisesRegex(ValueError, "Wait"):
            validate([step(action="wait", duration_s=5)])

    def test_duration_and_budget(self):
        for bad in (step(duration_s=1), step(duration_s=True), step(duration_s=float("nan"))):
            with self.assertRaises(ValueError):
                validate([bad])
        with self.assertRaisesRegex(ValueError, "budget"):
            validate([step(action="inspect", duration_s=121)])

    def test_order_and_action(self):
        for bad in (step(priority=True), step(priority=2), step(action="drive")):
            with self.assertRaises(ValueError):
                validate([bad])

    def test_extra_and_duplicate_json_fields(self):
        with self.assertRaises(ValueError):
            validate([dict(step(), metric_xy=[0, 0])])
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            validate_proposal('{"confidence":0.9,"confidence":0.1,"waypoints":[]}',
                              approved_graph=GRAPH, start_zone="start")

    def test_confidence_and_empty_plan(self):
        for conf in (True, .1, float("inf")):
            with self.assertRaises(ValueError):
                validate([step()], confidence=conf)
        with self.assertRaises(ValueError):
            validate([])

    def test_unknown_graph_edge(self):
        with self.assertRaisesRegex(ValueError, "graph"):
            validate_proposal('{"confidence":0.9,"waypoints":[]}',
                              approved_graph={"start": {"unknown"}}, start_zone="start")


    def test_oversized_numeric_fields_rejected_as_value_error(self):
        huge = 10 ** 400
        for steps, confidence, kwargs in (
                ([step()], huge, {}),
                ([step(action="inspect", duration_s=huge)], .9, {}),
                ([step()], .9, {"min_confidence": huge}),
                ([step()], .9, {"max_dwell_s": huge})):
            with self.subTest(kwargs=kwargs, confidence=confidence):
                with self.assertRaises(ValueError):
                    validate(steps, confidence=confidence, **kwargs)

    def test_malformed_graph_or_start_rejected_as_value_error(self):
        raw = json.dumps(dict(confidence=.9, waypoints=[step()]))
        for graph, start in ((GRAPH, []), (None, "start"),
                             (["start"], "start"), (GRAPH, None)):
            with self.subTest(graph=graph, start=start):
                with self.assertRaisesRegex(ValueError, "graph"):
                    validate_proposal(raw, approved_graph=graph, start_zone=start)


if __name__ == "__main__":
    unittest.main()
