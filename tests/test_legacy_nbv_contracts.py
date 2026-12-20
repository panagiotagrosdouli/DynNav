import numpy as np
import pytest
from core.mi_nbv_planner import MINBVPlanner, load_prob_grid_from_csv
from core.vla_nbv_planner import score_viewpoint, generate_viewpoints


def test_duplicate_cells_count_once():
    planner = MINBVPlanner()
    grid = np.full((2, 3), 0.5)
    assert planner.information_gain_view(grid, [(0, 0)] * 2) == planner.information_gain_view(grid, [(0, 0)])


@pytest.mark.parametrize("p", [-0.1, 1.1, np.nan])
def test_invalid_probability(p):
    with pytest.raises(ValueError):
        MINBVPlanner().cell_entropy(p)


def test_negative_visible_index():
    with pytest.raises(ValueError):
        MINBVPlanner().information_gain_view(np.ones((2, 2)), [(-1, 0)])


def test_csv_preserves_single_row(tmp_path):
    path = tmp_path / "grid.csv"
    path.write_text("a,b,c,d\n0.1,0.2,0.3,0.4\n")
    assert load_prob_grid_from_csv(path).shape == (1, 4)


def test_invalid_viewpoint():
    grid = np.ones((2, 3))
    assert score_viewpoint(-0.1, 0, grid, grid) == -9999
    with pytest.raises(ValueError):
        score_viewpoint(0, 0, grid, grid.T)
    with pytest.raises(ValueError):
        generate_viewpoints(0, 0, count=0)
