import pytest
from dynnav.config import DynNavConfig


@pytest.mark.parametrize("kwargs", [
    {"width": 0}, {"height": 2.5}, {"seed": -1},
    {"max_expansions": True}, {"n_scenarios": 0},
    {"obstacle_density": 1.1}, {"unknown_fraction": -0.1},
    {"risk_weight": float("nan")}, {"returnability_weight": -1},
    {"cvar_alpha": 1}, {"cvar_alpha": float("inf")},
])
def test_invalid_config(kwargs):
    with pytest.raises(ValueError):
        DynNavConfig(**kwargs)


def test_yaml_validation(tmp_path):
    path = tmp_path / "config.yaml"
    path.write_text("width: 0\n")
    with pytest.raises(ValueError):
        DynNavConfig.from_yaml(path)


def test_default_roundtrip():
    config = DynNavConfig()
    assert DynNavConfig(**config.to_dict()) == config
