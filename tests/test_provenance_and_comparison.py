"""Generated results say where they come from and do not replace kept ones."""

import json

import pytest

from dynnav import provenance
from dynnav.experiments import planner_comparison as comparison


def test_record_names_kind_seed_and_configuration(tmp_path):
    record = provenance.collect(kind="synthetic", config={"a": 1}, seed=3, trials=5, output=tmp_path)
    assert record["kind"] == "synthetic" and record["seed"] == 3 and record["config"] == {"a": 1}
    assert record["packages"]["numpy"]
    provenance.write(tmp_path / "p.json", record)
    assert json.loads((tmp_path / "p.json").read_text())["trials"] == 5


@pytest.mark.parametrize("bad", [{"kind": "real"}, {"kind": "physical"}, {"kind": "replayed"}, {"trials": -1}])
def test_vague_records_are_refused(bad):
    options = {"kind": "synthetic", "config": {}, "seed": 0, "trials": 1, "output": "x", **bad}
    with pytest.raises(ValueError):
        provenance.collect(**options)


def test_kept_results_are_protected(tmp_path):
    kept = provenance.Path(provenance.__file__).resolve().parents[1] / "results/closed_loop/trials.jsonl"
    if provenance._git("rev-parse", "HEAD") is None or not kept.exists():
        pytest.skip("needs a git clone")
    with pytest.raises(FileExistsError):
        provenance.protect(kept)
    provenance.protect(kept, overwrite=True)
    (tmp_path / "new").write_text("x")
    provenance.protect(tmp_path / "new")


def test_comparison_is_repeatable_and_complete(tmp_path):
    comparison.main(["--smoke", "--out", str(tmp_path)])
    table = {row["planner"]: row for row in json.loads((tmp_path / "summary.json").read_text())}
    assert set(table) == set(comparison.PLANNERS)
    assert table["A*"]["extra_steps"] == 0
    assert json.loads((tmp_path / "provenance.json").read_text())["kind"] == "synthetic"
    config = comparison.ComparisonConfig(scenes=1)
    again = [[{k: v for k, v in r.items() if k != "milliseconds"} for r in comparison.run(config)] for _ in range(2)]
    assert again[0] == again[1]


def test_same_optimum_for_raw_and_compressed_history(tmp_path):
    rows = comparison.run(comparison.ComparisonConfig(seed=5, scenes=3))
    value = {(r["scene"], r["planner"]): r["return_probability"] for r in rows}
    for scene in range(3):
        assert value[scene, "History-aware"] == pytest.approx(value[scene, "Compressed history"])


@pytest.mark.parametrize("bad", [{"scenes": 0}, {"size": 3}, {"density": 0.9}, {"hazards": 13}, {"seed": -1}])
def test_invalid_comparisons_are_refused(bad):
    with pytest.raises(ValueError):
        comparison.ComparisonConfig(**bad)


def test_comparison_refuses_scenes_that_cannot_exist(monkeypatch):
    monkeypatch.setattr(comparison, "MAX_DRAWS", 20)
    with pytest.raises(ValueError, match="too small"):
        comparison.ComparisonConfig(size=4, density=0.0, scenes=1)
    crowded = comparison.ComparisonConfig(size=30, density=0.49, scenes=1)
    with pytest.raises(ValueError, match="lower density"):
        comparison.make_scene(crowded, 0)
