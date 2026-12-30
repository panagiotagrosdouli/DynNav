import sys
from pathlib import Path

import numpy as np
import pytest
import yaml

FOLDER = Path(__file__).resolve().parents[1] / "research_experiments/replicated"
sys.path.insert(0, str(FOLDER))
import study  # noqa: E402

PROTOCOL = yaml.safe_load((FOLDER / "protocol.yaml").read_text(encoding="utf-8"))["contributions"]
LIGHT = [c for c in study.STUDIES if c not in {"C01", "C07", "C12", "C15", "C21", "C22", "C24"}]


def test_protocol_is_complete():
    assert list(PROTOCOL) == list(study.STUDIES) == [f"C{i:02d}" for i in range(1, 27)]
    for plan in PROTOCOL.values():
        assert set(plan) == {"units", "better", "probe", "metric", "baseline", "hypothesis"}
        assert plan["better"] in {"higher", "lower"} and plan["probe"] in {"open", "mechanism"} and plan["units"] >= 40


@pytest.mark.parametrize("cid", LIGHT)
def test_units_are_finite_and_reproducible(cid):
    seed = study.SPLITS["development"] + 1
    first, again = study.STUDIES[cid](seed), study.STUDIES[cid](seed)
    assert first == again
    assert np.isfinite(first[:2]).all()


@pytest.mark.parametrize("cid", ["C08", "C12", "C25"])
def test_fitting_data_never_shares_a_stream_with_a_unit(cid):
    fitting = study.fitting_generator(cid).random(4)
    for unit in range(PROTOCOL[cid]["units"]):
        for offset in study.SPLITS.values():
            assert not np.array_equal(fitting, study.generator(cid, offset + unit).random(4))


def test_analysis_finds_a_real_difference_and_not_a_null_one():
    rng = np.random.default_rng(0)
    base = rng.normal(size=200)
    real = study.analyse(base - 0.5 + rng.normal(0, 0.5, 200), base, "lower")
    null = study.analyse(base + rng.normal(0, 0.5, 200), base, "lower")
    assert real["ci95_high"] < 0 and real["p_two_sided"] < 0.001
    assert null["p_two_sided"] > 0.05
    assert study.verdict({**real, "p_holm": real["p_two_sided"]}, "lower") == "supported"
    assert study.verdict({**real, "p_holm": real["p_two_sided"]}, "higher") == "contradicted"
    assert study.verdict({**null, "p_holm": null["p_two_sided"]}, "lower") == "not shown"


def test_identical_methods_are_never_significant():
    row = study.analyse(np.ones(50), np.ones(50), "higher")
    assert row["p_two_sided"] == 1.0 and row["difference"] == 0.0


def test_holm_adjustment():
    adjusted = study.holm({"a": 0.01, "b": 0.04, "c": 0.03})
    assert adjusted == pytest.approx({"a": 0.03, "c": 0.06, "b": 0.06})
