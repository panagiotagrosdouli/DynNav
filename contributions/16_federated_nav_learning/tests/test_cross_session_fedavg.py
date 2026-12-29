import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
from eval_cross_session_fedavg import EXPECTED_DYNAMICS_SHA, TEST, TRAIN, check_source_hashes, prepare_sessions


def fixture():
    return {name: np.tile([0.01 * i, 0., 0.02, 0.1 * i, 0.2, .07], (200 + i, 1))
            for i, name in enumerate((*TRAIN, TEST), 1)}


def test_disjoint_complete_sessions():
    _, _, _, _, clients, test, _ = prepare_sessions(fixture())
    assert [len(c) for c in clients] == [201, 202, 203]
    assert len(test) == 204
    assert np.array_equal(np.concatenate([*clients, test]), np.arange(810))


def test_heldout_values_do_not_change_training_normalization():
    data = fixture()
    before = prepare_sessions(data)
    data[TEST][:, :5] = 10000
    after = prepare_sessions(data)
    train = np.concatenate(before[4])
    for a, b in zip(before[6], after[6], strict=False):
        np.testing.assert_array_equal(a, b)
    np.testing.assert_array_equal(before[2][train], after[2][train])
    np.testing.assert_array_equal(before[3][train], after[3][train])


@pytest.mark.parametrize("kind", ["missing", "nonfinite", "invalid_dt", "short"])
def test_invalid_sessions(kind):
    data = fixture()
    if kind == "missing":
        del data[TEST]
    elif kind == "nonfinite":
        data[TEST][0, 0] = np.nan
    elif kind == "invalid_dt":
        data[TRAIN[0]][0, 5] = 0
    else:
        data[TEST] = data[TEST][:10]
    with pytest.raises(ValueError):
        prepare_sessions(data)


def test_source_hash_checks():
    hashes = {TRAIN[0]: "a" * 64, TRAIN[1]: EXPECTED_DYNAMICS_SHA, TRAIN[2]: "b" * 64, TEST: "c" * 64}
    check_source_hashes(hashes)
    with pytest.raises(ValueError, match="distinct"):
        check_source_hashes(dict(hashes, **{TEST: hashes[TRAIN[0]]}))
    with pytest.raises(ValueError, match="mismatch"):
        check_source_hashes(dict(hashes, dynamics_0="d" * 64))
