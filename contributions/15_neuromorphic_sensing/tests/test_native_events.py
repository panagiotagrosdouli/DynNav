import hashlib
import sys
from pathlib import Path
from zipfile import ZipFile

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
from eval_native_events import read_events, summarize, run


def test_exact_time_and_polarity():
    e = read_events([b"0.000001 2 3 0", b"0.000002 2 3 1"])
    assert e.tolist() == [[1, 2, 3, 0], [2, 2, 3, 1]]


@pytest.mark.parametrize("bad", ["nan 0 0 1", "0.0000001 0 0 1", "0 240 0 1", "0 0 0 2", "0 0 0 1"])
def test_invalid_stream_rejected(bad):
    with pytest.raises(ValueError):
        read_events(["0.000001 0 0 1", bad])


def test_half_open_bins_empty_window_and_tail():
    e = read_events(["0 0 0 1", "0.010000 0 0 0", "0.030000 0 0 1"])
    r = summarize(e, width=1, height=1)
    assert r["window_event_counts"] == [1, 1, 0]
    assert r["events_in_partial_tail"] == 1
    assert r["empty_windows"] == 1
    assert 0 < r["mean_time_surface_energy"] < 1


def test_archive_hash_and_claim_boundary(tmp_path):
    archive = tmp_path / "sample.zip"
    with ZipFile(archive, "w") as z:
        z.writestr("sample/events.txt", "0 0 0 1\n0.02 0 0 0\n")
    data = archive.read_bytes()
    blob = hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
    with pytest.raises(ValueError, match="hash mismatch"):
        run(archive, tmp_path / "bad.json", "wrong")
    report = run(archive, tmp_path / "report.json", blob)
    assert report["physical_robot_trials"] == 0
    assert report["hardware_latency_measured"] is False
    assert report["obstacle_ground_truth_evaluated"] is False


def test_fractional_microseconds_opt_in_and_original_order():
    rows = ["0.0000019 0 0 1", "0.0000021 0 0 0", "0.0000022 0 0 1"]
    with pytest.raises(ValueError):
        read_events(rows)
    assert read_events(rows, floor_submicroseconds=True)[:, 0].tolist() == [1, 2, 2]
    with pytest.raises(ValueError, match="before quantization"):
        read_events([rows[2], rows[1]], floor_submicroseconds=True)
    with pytest.raises(ValueError):
        read_events(["-0.0000001 0 0 1", rows[0]], floor_submicroseconds=True)
