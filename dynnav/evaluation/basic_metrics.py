from __future__ import annotations


def path_length(path: list[tuple[int, int]]) -> int:
    """Return the number of steps in a path."""
    return max(0, len(path) - 1)


def total_signal(values: list[float]) -> float:
    """Return the sum of the values."""
    return float(sum(values))


__all__ = ["path_length", "total_signal"]
