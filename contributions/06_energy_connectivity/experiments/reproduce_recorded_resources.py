"""Reproduce independent recorded WiFi and measured power audits, without ROS."""
import argparse
from collections import Counter
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import statistics
import sys
from urllib.parse import quote
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[3]
RESULTS = Path(__file__).resolve().parents[1] / "results"
sys.path.insert(0, str(ROOT / "ros2_ws/src/dynnav_c06_resources"))
from dynnav_c06_resources.telemetry import valid_rssi


def verified_bytes(manifest, item, cache):
    path = cache / item["sha"]
    if not path.exists():
        url = ("https://raw.githubusercontent.com/" + manifest["source_repo"] + "/"
               + manifest["source_commit"] + "/" + quote(item["path"], safe="/"))
        with urlopen(url, timeout=90) as response:
            raw = response.read(item["bytes"] + 1)
    else:
        raw = path.read_bytes()
    blob = hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
    if len(raw) != item["bytes"] or blob != item["sha"]:
        raise ValueError(f"source integrity mismatch: {item['path']}")
    path.write_bytes(raw)
    return raw


def wifi(raw):
    reader = csv.reader(io.StringIO(raw.decode("ascii")), delimiter=";")
    header = next(reader)
    if len(header) != 9 or header[:3] != ["TIMESTAMP", "MAC_ADDRESS", "RSSI"]:
        raise ValueError("unexpected WiFi header")
    accepted, rejected, stamps = [], Counter(), set()
    for row in reader:
        if len(row) != 9:
            raise ValueError("malformed WiFi row")
        value = valid_rssi(row[2])
        if value is None:
            rejected[row[2]] += 1
        else:
            accepted.append(value)
            stamps.add(row[0])
    if not accepted:
        raise ValueError("no valid RSSI")
    return dict(total=len(accepted)+sum(rejected.values()), accepted=len(accepted),
                rejected=sum(rejected.values()), rejected_values=dict(rejected),
                median_dbm=statistics.median(accepted), min_dbm=min(accepted),
                max_dbm=max(accepted), weak_below_minus75=sum(x < -75 for x in accepted),
                distinct_accepted_timestamp_strings=len(stamps))


def power(raw):
    rows = list(csv.reader(io.StringIO(raw.decode("ascii"))))
    selected = []
    for row in rows:
        if len(row) != 6:
            raise ValueError("malformed power row")
        index, mw = int(row[0]), float(row[4])
        if not math.isfinite(mw) or mw < 0:
            raise ValueError("invalid measured power")
        if index > 0 and len(selected) < 24000:
            selected.append((index, mw))
    if [i for i, _ in selected] != list(range(1, 24001)):
        raise ValueError("missing or nonconsecutive sample indices")
    values = [mw for _, mw in selected]
    joules = math.fsum(values) / 200000
    return dict(raw_rows=len(rows), window_first_index=1, window_last_index=24000,
                window_samples=24000, nominal_duration_s=120, nonconsecutive=0,
                mean_power_w=math.fsum(values)/24000000,
                min_power_w=min(values)/1000, max_power_w=max(values)/1000,
                observed_energy_j_nominal=joules, observed_energy_wh_nominal=joules/3600)


def reproduce(manifest_path, evaluator, cache):
    manifest = json.loads(manifest_path.read_text())
    output = []
    for item in manifest["files"]:
        result = evaluator(verified_bytes(manifest, item, cache))
        for key, value in result.items():
            expected = item[key]
            if isinstance(value, float):
                if not math.isclose(value, expected, rel_tol=1e-10, abs_tol=1e-10):
                    raise AssertionError((item["path"], key, value, expected))
            elif value != expected:
                raise AssertionError((item["path"], key, value, expected))
        output.append({"path": item["path"], "sha": item["sha"], **result})
    return {"source_repo": manifest["source_repo"], "source_commit": manifest["source_commit"],
            "files": output}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    result = {
        "scope": "Native offline Python; separate robots and recordings; no DDS or mission feasibility claim",
        "wifi": reproduce(RESULTS / "c06_mir100_cross_recording_rssi_2026-12-14.json", wifi, args.cache),
        "power": reproduce(RESULTS / "c06_turtlebot_msr2021_measured_power_2026-12-14.json", power, args.cache),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
