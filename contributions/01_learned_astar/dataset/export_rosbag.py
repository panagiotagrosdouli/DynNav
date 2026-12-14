"""Read-only rosbag2 topic audit and last recorded OccupancyGrid export."""
import argparse
import hashlib
import json
from pathlib import Path


def hashes(root):
    result = {}
    for p in sorted(root.rglob("*")):
        if p.is_symlink():
            raise ValueError("symlinks unsupported")
        if p.is_file():
            h = hashlib.sha256()
            with p.open("rb") as f:
                for chunk in iter(lambda: f.read(1024 * 1024), b""):
                    h.update(chunk)
            result[str(p.relative_to(root))] = h.hexdigest()
    return result


def main():
    import rosbag2_py
    from rclpy.serialization import deserialize_message
    from nav_msgs.msg import OccupancyGrid

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bag", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--site", required=True)
    parser.add_argument("--split", required=True, choices=["development", "calibration", "heldout"])
    parser.add_argument("--source-class", required=True, choices=["own_physical_declared", "external_recorded", "simulation"])
    parser.add_argument("--storage", default="mcap", choices=["mcap", "sqlite3"])
    parser.add_argument("--scan", default="/scan")
    parser.add_argument("--odom", default="/odom")
    parser.add_argument("--map", default="/map")
    a = parser.parse_args()
    bag, out = Path(a.bag).resolve(), Path(a.out).resolve()
    if not (bag / "metadata.yaml").is_file() or out.exists() or bag in out.parents or out in bag.parents:
        raise ValueError("finalized source bag and separate new output directory required")
    before = hashes(bag)
    reader = rosbag2_py.SequentialReader()
    reader.open(rosbag2_py.StorageOptions(uri=str(bag), storage_id=a.storage),
                rosbag2_py.ConverterOptions("cdr", "cdr"))
    types = {x.name: x.type for x in reader.get_all_topics_and_types()}
    required = {a.scan: "sensor_msgs/msg/LaserScan", a.odom: "nav_msgs/msg/Odometry",
                a.map: "nav_msgs/msg/OccupancyGrid", "/tf": "tf2_msgs/msg/TFMessage",
                "/tf_static": "tf2_msgs/msg/TFMessage"}
    if any(types.get(t) != typ for t, typ in required.items()):
        raise ValueError("missing required topic type")
    stats, last = {}, None
    while reader.has_next():
        topic, raw, stamp = reader.read_next()
        r = stats.setdefault(topic, {"count": 0, "first_bag_ns": stamp, "last_bag_ns": stamp, "backward_intervals": 0})
        r["backward_intervals"] += int(stamp < r["last_bag_ns"])
        r["count"] += 1
        r["last_bag_ns"] = stamp
        if topic == a.map:
            msg = deserialize_message(raw, OccupancyGrid)
            info, cells = msg.info, list(msg.data)
            if info.width <= 0 or info.height <= 0 or len(cells) != info.width * info.height or any(not -1 <= v <= 100 for v in cells) or not 0 < info.resolution < float("inf"):
                raise ValueError("invalid occupancy grid")
            o = info.origin
            last = {"site_id": a.site, "split": a.split, "evidence_class": a.source_class,
                    "frame_id": msg.header.frame_id, "bag_stamp_ns": stamp,
                    "header_stamp_ns": msg.header.stamp.sec * 10**9 + msg.header.stamp.nanosec,
                    "width": info.width, "height": info.height, "resolution": info.resolution,
                    "origin_position": [o.position.x, o.position.y, o.position.z],
                    "origin_quaternion_xyzw": [o.orientation.x, o.orientation.y, o.orientation.z, o.orientation.w],
                    "occupancy": cells}
    if last is None or any(t not in stats for t in required) or hashes(bag) != before:
        raise ValueError("empty required topic or source modified")
    out.mkdir(parents=True, exist_ok=False)
    raw = json.dumps(last, allow_nan=False).encode()
    (out / "map.json").write_bytes(raw)
    report = {"site_id": a.site, "split": a.split, "declared_source_class": a.source_class,
              "storage": a.storage, "source_files_sha256": before, "topic_types": types,
              "topic_counts_and_bag_timestamps": stats, "map_sha256": hashlib.sha256(raw).hexdigest(),
              "limitations": ["source classification declared, not independently authenticated",
                              "no sensor clock, calibration, TF or footprint validation",
                              "last recorded SLAM map is not independent ground truth"]}
    (out / "manifest.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
