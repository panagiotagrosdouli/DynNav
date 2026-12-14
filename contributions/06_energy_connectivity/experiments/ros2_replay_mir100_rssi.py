"""Validate pinned real MiR100 WiFi recording; optionally replay one AP through ROS 2."""
import argparse
from collections import Counter
import csv
import hashlib
import io
import json
from pathlib import Path
from statistics import median
import time

from dynnav_c06_resources.telemetry import valid_rssi

SOURCE_SHA256 = "55363c80f0addb084e4281f2bf158e7616185e105e612cf78150c27aa6244f70"
SOURCE_BLOB = "9a9c60dfb52bbedf897ec2e9e878a9c51d211174"


def load(path):
    raw = path.read_bytes()
    if (len(raw) != 397648 or hashlib.sha256(raw).hexdigest() != SOURCE_SHA256
            or hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest() != SOURCE_BLOB):
        raise ValueError("pinned MiR100 source bytes do not match")
    reader = csv.DictReader(io.StringIO(raw.decode("ascii")), delimiter=";")
    if reader.fieldnames != ["TIMESTAMP", "MAC_ADDRESS", "RSSI", "POSITION_X", "POSITION_Y",
                             "ORIENTATION", "VELOCITY_LINEAR", "VELOCITY_ANGULAR", "TRAJ"]:
        raise ValueError("unexpected CSV schema")
    rows = []
    for r in reader:
        if not r["TIMESTAMP"].startswith("2024-07-05") or not r["MAC_ADDRESS"]:
            raise ValueError("unexpected date or missing anchor")
        rows.append((r["MAC_ADDRESS"], float(r["RSSI"])))
    if len(rows) != 2818:
        raise ValueError("unexpected row count")
    return rows


def summary(rows):
    results = [valid_rssi(value) for _, value in rows]
    valid = [v for v in results if v is not None]
    return dict(total=len(rows), accepted=len(valid), rejected=results.count(None),
                median_dbm=median(valid), min_dbm=min(valid), max_dbm=max(valid),
                weak_below_minus75=sum(v < -75 for v in valid))


def replay(rows):
    # One AP, selected deterministically by observed record count. Preserve file
    # order; deliberately use acknowledgement-paced timing, not source timing.
    import rclpy
    from sensor_msgs.msg import BatteryState
    from std_msgs.msg import Float64, String
    from rclpy.qos import qos_profile_sensor_data

    counts = Counter(anchor for anchor, _ in rows)
    anchor = min(counts, key=lambda a: (-counts[a], a))
    values = [v for a, v in rows if a == anchor]
    indices = sorted({i*(len(values)-1)//11 for i in range(12)})
    selected = [values[i] for i in indices]
    rclpy.init()
    node = rclpy.create_node("c06_mir100_replay")
    pub = node.create_publisher(Float64, "/wifi/rssi_dbm", qos_profile_sensor_data)
    diagnostics = []
    sub = node.create_subscription(String, "/dynnav/c06/telemetry",
                                   lambda m: diagnostics.append(json.loads(m.data)), 10)

    def wait(predicate, seconds=10):
        deadline = time.monotonic()+seconds
        while rclpy.ok() and time.monotonic() < deadline:
            rclpy.spin_once(node, timeout_sec=0.1)
            value = predicate()
            if value is not None:
                return value
        raise RuntimeError("C06 diagnostic wait expired")

    try:
        wait(lambda: True if pub.get_subscription_count() > 0 and
             sub.get_publisher_count() > 0 else None)
        startup = wait(lambda: diagnostics[-1] if diagnostics else None)
        assert startup["data_mode_declared"] == "recorded_dataset"
        assert startup["rssi_received_count"] == 0
        assert startup["observed_discharge_wh"] is None
        trace = []
        for n, value in enumerate(selected, 1):
            msg = Float64()
            msg.data = value
            pub.publish(msg)
            row = wait(lambda: next((d for d in diagnostics if d["rssi_received_count"] == n), None))
            expected = valid_rssi(value)
            assert row["rssi_dbm"] == expected
            assert row["rssi_receipt_fresh"] == (expected is not None)
            assert row["observed_discharge_wh"] is None and not row["battery_fresh"]
            assert row["actuation_commanded"] is False
            trace.append(dict(index=indices[n-1], expected_rssi_dbm=expected, diagnostic=row))
        return {"source_timing_preserved": False, "ap_observation_count": len(values),
                "selected_count": len(selected), "trace": trace}
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--ros", action="store_true")
    args = parser.parse_args()
    rows = load(args.csv)
    report = {"scope": "recorded WiFi values; no battery data or live robot",
              "source_sha256": SOURCE_SHA256, "summary": summary(rows)}
    assert report["summary"] == dict(total=2818, accepted=2637, rejected=181,
                                     median_dbm=-53.0, min_dbm=-119.0,
                                     max_dbm=-28.0, weak_below_minus75=12)
    if args.ros:
        report["ros"] = replay(rows)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, allow_nan=False)+"\n")


if __name__ == "__main__":
    main()
