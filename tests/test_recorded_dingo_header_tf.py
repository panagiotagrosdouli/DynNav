"""Conservative offline sensor header / TF inventory regression tests."""

from types import SimpleNamespace

import pytest

from scripts.audit_recorded_dingo_header_tf import (
    stamp_ns, summarize_header_offsets, tf_graph_report,
)


def test_ros1_stamp_conversion() -> None:
    assert stamp_ns(SimpleNamespace(sec=3, nanosec=40)) == 3_000_000_040
    assert stamp_ns(SimpleNamespace(secs=2, nsecs=900)) == 2_000_000_900
    assert stamp_ns(SimpleNamespace(sec=1, nanosec=1_000_000_000)) is None


def test_bag_minus_header_offsets_include_missing() -> None:
    result = summarize_header_offsets(
        [(1_000_000_000, 900_000_000), (2_000_000_000, None)],
        topic="/scan",
    )
    assert result["messages"] == 2
    assert result["missing_or_invalid_header_stamps"] == 1
    assert result["median_bag_minus_header_ms"] == 100


def test_tf_graph_is_topological_only() -> None:
    result = tf_graph_report(
        [("odom", "base_link"), ("base_link", "laser")],
        requested_source="laser", requested_target="odom",
    )
    assert result["undirected_frame_graph_path_exists"] is True
    assert result["time_varying_transform_lookup_validated"] is False


def test_missing_tf_chain_does_not_invent_alignment() -> None:
    result = tf_graph_report(
        [("map", "base_link")],
        requested_source="laser", requested_target="odom",
    )
    assert result["undirected_frame_graph_path_exists"] is False


def test_missing_stream_fails() -> None:
    with pytest.raises(ValueError):
        summarize_header_offsets([], topic="/scan")
