"""Topic contract fixtures; not DDS transport evidence."""
import re
import unittest
from consensus_topics import AGENT_COUNT, consensus_topic


class TopicContractTest(unittest.TestCase):
    def test_names_are_absolute_unique_and_valid_tokens(self):
        names = [consensus_topic(kind, i) for kind in ("state", "pose")
                 for i in range(AGENT_COUNT)]
        self.assertEqual(len(set(names)), 8)
        for name in names:
            self.assertRegex(name, r"^(/[A-Za-z_][A-Za-z0-9_]*)+$")

    def test_exact_agent_mapping(self):
        for i in range(AGENT_COUNT):
            self.assertEqual(consensus_topic("state", i), f"/c26/consensus/state/agent_{i}")
            self.assertEqual(consensus_topic("pose", i), f"/c26/consensus/pose/agent_{i}")

    def test_old_numeric_tokens_fail_contract(self):
        for kind in ("state", "pose"):
            for i in range(AGENT_COUNT):
                self.assertIsNone(re.fullmatch(r"(/[A-Za-z_][A-Za-z0-9_]*)+",
                                             f"/c26/consensus/{kind}/{i}"))

    def test_invalid_inputs_rejected(self):
        for i in (-1, 4, True, 1.0, "1", None):
            with self.subTest(index=i), self.assertRaises(ValueError):
                consensus_topic("state", i)
        for kind in ("", "cmd_vel", "state/other", None):
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                consensus_topic(kind, 0)

    def test_native_rclpy_validator_when_available(self):
        try:
            from rclpy.validate_topic_name import validate_topic_name
        except ModuleNotFoundError:
            self.skipTest("rclpy unavailable")
        for kind in ("state", "pose"):
            for i in range(AGENT_COUNT):
                validate_topic_name(consensus_topic(kind, i))


if __name__ == "__main__":
    unittest.main()
