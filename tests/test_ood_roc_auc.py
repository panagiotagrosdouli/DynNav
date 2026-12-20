"""ROC AUC regression tests."""

import numpy as np
import pytest

pytest.importorskip("torch")

from neural_uncertainty.run_ood_detection_eval import compute_roc_auc  # noqa: E402


@pytest.mark.parametrize(
    "scores,expected",
    [
        ([0, 1, 2, 3], 1.0),
        ([3, 2, 1, 0], 0.0),
        ([1, 1, 1, 1], 0.5),
        ([0, 1, 1, 2], 0.875),
    ],
)
def test_auc(scores, expected):
    fpr, tpr, auc = compute_roc_auc(scores, [0, 0, 1, 1])
    assert auc == pytest.approx(expected)
    assert np.all(np.diff(fpr) >= 0)
    assert np.all(np.diff(tpr) >= 0)
    assert (fpr[0], tpr[0]) == (0, 0)
    assert (fpr[-1], tpr[-1]) == (1, 1)


@pytest.mark.parametrize(
    "scores,labels",
    [
        ([], []),
        ([1, 2], [0]),
        ([1, 2], [0, 2]),
        ([1, 2], [0, 0]),
        ([1, 2], [1, 1]),
        ([float("nan"), 2], [0, 1]),
        ([1, float("inf")], [0, 1]),
        ([[1, 2]], [[0, 1]]),
    ],
)
def test_invalid_roc_inputs(scores, labels):
    with pytest.raises(ValueError):
        compute_roc_auc(scores, labels)
