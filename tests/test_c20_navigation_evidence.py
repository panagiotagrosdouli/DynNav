"""C20 outcome evaluation regressions; synthetic fixtures are tests only."""
import sys
from pathlib import Path
import numpy as np
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts/rendered_fleet"))
from failure_evaluate import explanation,fit,logits,metrics,sigmoid,evaluate


def test_fit_and_selective_metrics():
    x=np.array([[-2.],[-1.],[1.],[2.]])
    y=np.array([0,0,1,1])
    model=fit(x,y)
    assert model["loss"][-1]<model["loss"][0]
    assert metrics(y,sigmoid(logits(model,x)))["accuracy"]==1.
    abstain=metrics(y,np.full(4,.5))
    assert abstain["retained"]==0 and abstain["selective_accuracy"] is None
    assert abstain["brier"]==.25


def test_no_unsupported_causal_claim():
    row=dict(id="test",features=[.2,.1,.15,.4],images=[])
    for p in (0.,.5,1.):
        result=explanation(row,p)
        assert not result["root_causes"]
        assert result["unsupported_causal_claims"]==0
    assert explanation(row,.5)["assessment"]=="abstain"
    with pytest.raises(ValueError):
        explanation(row,float("nan"))


def test_group_split_isolation():
    rows=[dict(id=f"{b}-{j}",batch=b,label=j%2,features=[float(j%2),.1,.2,.5],images=[])
          for b in range(6) for j in range(4)]
    result=evaluate(rows)
    assert result["models"]["fusion"]["heldout"]["n"]==8
    changed=[dict(r,features=[100.,1.,2.,3.]) if r["batch"] in (4,5) else r for r in rows]
    assert evaluate(changed)["models"]["fusion"]["model"]==result["models"]["fusion"]["model"]
