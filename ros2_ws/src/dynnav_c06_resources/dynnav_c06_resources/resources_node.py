"""Passive C06 telemetry node. No velocity output or resource guarantee."""
import json
import math
import time

import rclpy
from rclpy.clock import Clock, ClockType
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import BatteryState
from std_msgs.msg import Float64, String

from .telemetry import DischargeIntegrator, valid_rssi


class ResourcesNode(Node):
    def __init__(self):
        super().__init__("resources", namespace="/dynnav/c06")
        self.declare_parameter("max_age_s", 2.0)
        self.declare_parameter("max_gap_s", 2.0)
        self.declare_parameter("robot_id", "")
        self.declare_parameter("data_mode", "unspecified")
        self.declare_parameter("battery_topic", "/battery_state")
        self.declare_parameter("rssi_topic", "/wifi/rssi_dbm")
        self.age = self.get_parameter("max_age_s").value
        if not math.isfinite(self.age) or self.age <= 0:
            raise ValueError("positive finite max_age_s required")
        self.robot_id = self.get_parameter("robot_id").value
        self.mode = self.get_parameter("data_mode").value
        if not self.robot_id.strip() or self.mode not in (
                "recorded_dataset", "gazebo", "physical_robot", "synthetic_middleware"):
            raise ValueError("explicit robot_id and data_mode required")
        self.integrator = DischargeIntegrator(self.get_parameter("max_gap_s").value)
        self.battery_at = self.rssi_at = self.battery_stamp = None
        self.power = self.rssi = None
        self.rssi_received_count = 0
        self.pub = self.create_publisher(String, "telemetry", 10)
        self.battery_sub = self.create_subscription(
            BatteryState, self.get_parameter("battery_topic").value,
            self.on_battery, qos_profile_sensor_data)
        self.rssi_sub = self.create_subscription(
            Float64, self.get_parameter("rssi_topic").value,
            self.on_rssi, qos_profile_sensor_data)
        self.steady = Clock(clock_type=ClockType.STEADY_TIME)
        self.timer = self.create_timer(min(0.25, self.age/4), self.publish, clock=self.steady)

    def now_ros(self):
        return self.get_clock().now().nanoseconds / 1e9

    def on_battery(self, msg):
        stamp = msg.header.stamp.sec + msg.header.stamp.nanosec/1e9
        valid = msg.present and 0 <= self.now_ros()-stamp < self.age
        self.power = self.integrator.update(stamp, msg.voltage, msg.current, valid)
        self.battery_stamp = stamp if self.power is not None else None
        self.battery_at = time.monotonic() if self.power is not None else None

    def on_rssi(self, msg):
        self.rssi_received_count += 1
        self.rssi = valid_rssi(msg.data)
        self.rssi_at = time.monotonic() if self.rssi is not None else None

    def publish(self):
        now = time.monotonic()
        battery_fresh = (self.battery_at is not None and
                         0 <= now-self.battery_at < self.age and
                         0 <= self.now_ros()-self.battery_stamp < self.age)
        rssi_fresh = self.rssi_at is not None and 0 <= now-self.rssi_at < self.age
        data = self.integrator.summary()
        if not data["valid_intervals"]:
            data["observed_discharge_wh"] = None
        data.update(robot_id=self.robot_id, data_mode_declared=self.mode,
                    discharge_power_w=self.power if battery_fresh else None,
                    rssi_dbm=self.rssi if rssi_fresh else None,
                    battery_fresh=battery_fresh, rssi_receipt_fresh=rssi_fresh,
                    rssi_source_timestamp_available=False,
                    rssi_received_count=self.rssi_received_count,
                    actuation_commanded=False, mission_feasibility_established=False)
        msg = String()
        msg.data = json.dumps(data, allow_nan=False)
        self.pub.publish(msg)


def main():
    rclpy.init()
    node = None
    try:
        node = ResourcesNode()
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        if node is not None:
            node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
