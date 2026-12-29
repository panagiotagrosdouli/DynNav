"""Pure configuration tests; no ROS graph or robot commands."""
import unittest

from simulation_guard import require_simulation


class SimulationGuardTest(unittest.TestCase):
    def setUp(self):
        self.env = {"ROS_DOMAIN_ID": "43", "ROS_AUTOMATIC_DISCOVERY_RANGE": "LOCALHOST"}

    def test_explicit_intent_and_known_domains(self):
        for domain in ("43", "45"):
            require_simulation(True, dict(self.env, ROS_DOMAIN_ID=domain))

    def test_intent_missing(self):
        with self.assertRaises(ValueError):
            require_simulation(False, self.env)

    def test_unknown_or_missing_domain(self):
        for domain in ("0", "76", "", None):
            with self.assertRaises(ValueError):
                require_simulation(True, dict(self.env, ROS_DOMAIN_ID=domain))

    def test_remote_or_missing_discovery_range(self):
        for discovery in ("SUBNET", "SYSTEM_DEFAULT", "", None):
            with self.assertRaises(ValueError):
                require_simulation(True, dict(self.env, ROS_AUTOMATIC_DISCOVERY_RANGE=discovery))

    def test_static_peers_or_server(self):
        for key in ("ROS_STATIC_PEERS", "ROS_DISCOVERY_SERVER"):
            with self.assertRaises(ValueError):
                require_simulation(True, dict(self.env, **{key: "192.0.2.1"}))
