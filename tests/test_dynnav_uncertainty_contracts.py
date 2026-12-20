import numpy as np
import pytest
from dynnav.uncertainty.fields import fields


@pytest.mark.parametrize("known", [np.zeros((2, 2), dtype=int), np.zeros((3, 2), dtype=bool)])
def test_invalid_known(known):
    with pytest.raises(ValueError):
        fields(np.zeros((2, 2)), known, [])


@pytest.mark.parametrize("cell", [(-1, 0), (0.5, 0), (2, 0)])
def test_invalid_dynamic_cell(cell):
    with pytest.raises(ValueError):
        fields(np.zeros((2, 2)), np.zeros((2, 2), dtype=bool), [cell])


def test_fields_bounds_and_mask():
    grid = np.array([[0, 1], [0, 0]])
    known = np.array([[True, True], [False, False]])
    risk, uncertainty, recoverability = fields(grid, known, [(0, 0)])
    np.testing.assert_array_equal(uncertainty, ~known)
    for field in (risk, uncertainty, recoverability):
        assert np.all((field >= 0) & (field <= 1))
