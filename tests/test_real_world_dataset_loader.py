"""Software-only fixtures; not empirical navigation evidence."""
import numpy as np
import pandas as pd
import pytest

from neural_uncertainty.real_world_dataset_loader import RealWorldDatasetLoader


def make_loader(tmp_path, values, targets=None):
    path = tmp_path / "fixture.csv"
    pd.DataFrame({"feature": values, "target": targets if targets is not None else values}).to_csv(path, index=False)
    return RealWorldDatasetLoader(str(path))


def test_future_rows_do_not_change_reference_normalization(tmp_path):
    a = make_loader(tmp_path, [1, 3, 5, 7, 9])
    x_a, _ = a.build_feature_matrix(["feature"], "target")
    b = make_loader(tmp_path, [1, 3, 500, 700, 900])
    x_b, _ = b.build_feature_matrix(["feature"], "target")
    np.testing.assert_allclose(x_a[:2], x_b[:2])
    np.testing.assert_allclose(x_a[:2, 0], [-1, 1])


@pytest.mark.parametrize("fit_rows", [0, 5, -1, True])
def test_invalid_split(tmp_path, fit_rows):
    loader = make_loader(tmp_path, [1, 2, 3, 4, 5])
    with pytest.raises(ValueError, match="fit_rows"):
        loader.build_feature_matrix(["feature"], "target", fit_rows=fit_rows)


def test_nonfinite_feature(tmp_path):
    loader = make_loader(tmp_path, [1, 2, 3, np.inf, 5], [1, 2, 3, 4, 5])
    with pytest.raises(ValueError, match="Nonfinite feature"):
        loader.build_feature_matrix(["feature"], "target")


def test_nonfinite_target(tmp_path):
    loader = make_loader(tmp_path, [1, 2, 3, 4, 5], [1, 2, 3, np.inf, 5])
    with pytest.raises(ValueError, match="Nonfinite target"):
        loader.build_feature_matrix(["feature"], "target")


@pytest.mark.parametrize("features", [[], ["feature", "feature"], ["target"]])
def test_invalid_feature_selection(tmp_path, features):
    loader = make_loader(tmp_path, [1, 2, 3, 4, 5])
    with pytest.raises(ValueError):
        loader.build_feature_matrix(features, "target")


def test_large_finite_reference_values(tmp_path):
    loader = make_loader(tmp_path, [1e30, -1e30, 0, 1e30, -1e30], [1, 2, 3, 4, 5])
    x, _ = loader.build_feature_matrix(["feature"], "target")
    np.testing.assert_allclose(x[:, 0], [1, -1, 0, 1, -1])
    assert x.dtype == np.float32


def test_normalization_output_overflow_is_rejected(tmp_path):
    loader = make_loader(tmp_path, [0, 0, 1e35, 0, 0], [1, 2, 3, 4, 5])
    with pytest.raises(ValueError, match="Nonfinite normalization"):
        loader.build_feature_matrix(["feature"], "target")


@pytest.mark.parametrize("fit_rows", [0, -1, 5, True, 1.5])
def test_direct_normalization_rejects_invalid_split(tmp_path, fit_rows):
    loader = make_loader(tmp_path, [1, 2, 3, 4, 5])
    with pytest.raises(ValueError, match="fit_rows"):
        loader.normalize_column("feature", fit_rows)
