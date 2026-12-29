"""Bounded native DAVIS event-stream audit; no obstacle or hardware latency claim."""
from __future__ import annotations

import argparse
import hashlib
import json
from decimal import ROUND_FLOOR, Decimal, InvalidOperation
from pathlib import Path
from zipfile import ZipFile

import numpy as np


def read_events(lines, max_events=200_000, width=240, height=180, *, floor_submicroseconds=False):
    """Read RPG events in seconds; optionally floor to integer microseconds.

    Compare original decimal timestamps before quantization. The opt-in mode
    has less than one microsecond absolute quantization error per timestamp.
    """
    if max_events < 2 or width < 1 or height < 1:
        raise ValueError("Invalid event bounds")
    rows = []
    previous_stamp = None
    for number, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            t, x, y, p = line.split()
            stamp = Decimal(t.decode() if isinstance(t, bytes) else t) * 1_000_000
            if not stamp.is_finite() or stamp < 0 or stamp > int(np.iinfo(np.int64).max):
                raise ValueError("Timestamp outside sensor contract")
            if previous_stamp is not None and stamp < previous_stamp:
                raise ValueError("Nonmonotonic event stream before quantization")
            if not floor_submicroseconds and stamp != stamp.to_integral_value():
                raise ValueError("Expected integer microsecond timestamp")
            previous_stamp = stamp
            t, x, y, p = int(stamp.to_integral_value(rounding=ROUND_FLOOR)), int(x), int(y), int(p)
            if not (0 <= t <= np.iinfo(np.int64).max and 0 <= x < width and 0 <= y < height and p in (0, 1)):
                raise ValueError("Event outside sensor contract")
            if rows and t < rows[-1][0]:
                raise ValueError("Nonmonotonic event stream")
        except (ValueError, InvalidOperation, OverflowError) as exc:
            raise ValueError(f"Invalid event at line {number}: {exc}") from exc
        rows.append((t, x, y, p))
        if len(rows) == max_events:
            break
    if len(rows) < 2:
        raise ValueError("Insufficient events")
    return np.asarray(rows, dtype=np.int64)


def summarize(events, window_us=10_000, tau_us=30_000, width=240, height=180):
    """Half-open complete bins; evaluate time surfaces at bin end, not last event."""
    if window_us <= 0 or tau_us <= 0:
        raise ValueError("Window and decay must be positive")
    t = events[:, 0] - events[0, 0]
    n = int(t[-1] // window_us)
    if not 1 <= n <= 100_000:
        raise ValueError("Need bounded complete observation windows")
    edges = np.arange(n + 1, dtype=np.int64) * window_us
    cuts = np.searchsorted(t, edges, side="left")
    counts = np.diff(cuts)
    last = np.full((height, width, 2), -1, dtype=np.int64)
    surfaces = []
    for i, (start, stop) in enumerate(zip(cuts[:-1], cuts[1:], strict=False)):
        batch = events[start:stop]
        np.maximum.at(last, (batch[:, 2], batch[:, 1], 1 - batch[:, 3]), t[start:stop])
        seen = last >= 0
        values = np.exp(-(edges[i + 1] - last[seen]) / tau_us)
        surfaces.append(float(values.sum() / last.size))
    return {"events_read": len(events), "duration_us": int(t[-1]),
            "window_us": window_us, "tau_us": tau_us, "complete_windows": n,
            "events_in_complete_windows": int(cuts[-1]),
            "events_in_partial_tail": int(len(events) - cuts[-1]),
            "empty_windows": int(np.count_nonzero(counts == 0)),
            "on_events": int(events[:, 3].sum()),
            "off_events": int(len(events) - events[:, 3].sum()),
            "median_events_per_window": float(np.median(counts)),
            "p95_events_per_window": float(np.percentile(counts, 95)),
            "mean_time_surface_energy": float(np.mean(surfaces)),
            "window_event_counts": counts.tolist()}


def run(archive, out, expected_blob, max_events=200_000, *, floor_submicroseconds=False):
    data = archive.read_bytes()
    blob = hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
    if blob != expected_blob:
        raise ValueError("Source Git blob hash mismatch")
    with ZipFile(archive) as z:
        names = [name for name in z.namelist() if Path(name).name == "events.txt"]
        if len(names) != 1:
            raise ValueError("Expected exactly one events.txt member")
        with z.open(names[0]) as lines:
            events = read_events(lines, max_events=max_events, floor_submicroseconds=floor_submicroseconds)
    report = summarize(events)
    report.update(source_git_blob=blob, source_sha256=hashlib.sha256(data).hexdigest(),
                  archive_member=names[0], max_events=max_events,
                  timestamp_policy="floor_to_integer_microseconds" if floor_submicroseconds else "exact_integer_microseconds",
                  timestamp_quantization_error_bound_us_exclusive=1 if floor_submicroseconds else 0,
                  evidence="ordered native-format event prefix; source identity checked",
                  obstacle_ground_truth_evaluated=False, hardware_latency_measured=False,
                  snn_trained=False, physical_robot_trials=0)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--expected-blob", required=True)
    p.add_argument("--max-events", type=int, default=200_000)
    p.add_argument("--floor-submicroseconds", action="store_true",
                   help="Explicitly floor fractional microseconds, checking original ordering")
    a = p.parse_args()
    run(a.archive, a.out, a.expected_blob, a.max_events,
        floor_submicroseconds=a.floor_submicroseconds)


if __name__ == "__main__":
    main()
