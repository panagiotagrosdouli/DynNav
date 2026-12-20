"""History quotient index regression tests."""

import pytest

from dynnav.history_compression import HazardEventQuotient


@pytest.mark.parametrize("index", [-1, 2, 0.5, True, "0", float("nan")])
def test_invalid_history_index(index):
    quotient = HazardEventQuotient((((1, 0), 0.5),), (0, 0))
    with pytest.raises(ValueError):
        quotient.compress_active_indices(frozenset({index}))
    with pytest.raises(ValueError):
        quotient.hazard_belief_from_events(frozenset({index}))


def test_shared_event_compression():
    quotient = HazardEventQuotient((((1, 0), 0.5),), (0, 0))
    assert quotient.compress_active_indices(frozenset({0, 1})) == frozenset({0})
    assert quotient.hazard_belief_from_events(frozenset({0})).closure_probability == {(1, 0): 0.5}
