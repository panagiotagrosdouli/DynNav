"""Regression for history windows crossing rejected source intervals."""
import importlib.util
from pathlib import Path

import numpy as np
import pytest

spec=importlib.util.spec_from_file_location("c13_history_gap_trainer",Path(__file__).resolve().parents[1]/"experiments"/"train_real_dingo_action_dynamics.py")
m=importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

def test_no_window_crosses_missing_source_intervals():
    indices=np.arange(200)
    indices[100:]+=5
    seq=np.repeat(indices[:,None],6,axis=1).astype(np.float32)
    records,_=m.strict_block_windows(seq,8,source_indices=indices)
    uninterrupted,_=m.strict_block_windows(seq,8)
    assert len(records["train"][0]) == len(uninterrupted["train"][0])-8
    for X,_A,Y in records.values():
        np.testing.assert_array_equal(np.diff(X[:,:,0],axis=1),1)
        np.testing.assert_array_equal(Y[:,0]-X[:,-1,0],1)

def test_nonfinite_sequence_rejected():
    seq=np.ones((200,6))
    seq[15,0]=np.nan
    with pytest.raises(ValueError,match="finite"):
        m.strict_block_windows(seq)

def test_duplicate_source_interval_rejected():
    indices=np.arange(200)
    indices[20]=indices[19]
    with pytest.raises(ValueError,match="indices"):
        m.strict_block_windows(np.ones((200,6)),source_indices=indices)
