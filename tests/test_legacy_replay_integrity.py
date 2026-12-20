import pytest

from core.adaptive_belief_risk_planner import (
    run_adaptive_experiments, run_belief_risk_planner,
)


def test_source_sweep_not_overwritten(tmp_path):
    source = tmp_path / "sweep.csv"
    source.write_text("lambda,risk\n1,2\n")
    original = source.read_bytes()
    with pytest.raises(ValueError, match="overwrite"):
        run_adaptive_experiments(1, 0.5, source, config_path=str(source))
    assert source.read_bytes() == original


@pytest.mark.parametrize("count", [-1, 1.5, True])
def test_invalid_count_does_not_create_output(tmp_path, count):
    output = tmp_path / "output.csv"
    with pytest.raises(ValueError):
        run_adaptive_experiments(count, 0.5, output)
    assert not output.exists()


def test_missing_lambda_field_is_skipped(tmp_path):
    source = tmp_path / "sweep.csv"
    source.write_text(
        "risk,lambda,geom_length,num_cells,success\n"
        "2\n"
        "1,0.5,3,4,true\n"
    )
    result = run_belief_risk_planner(0.5, 0, str(source))
    assert result["success"]
    assert result["fused_risk"] == 1
