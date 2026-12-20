"""Configuration root validation regressions."""

import pytest

from dynnav.config import DynNavConfig


@pytest.mark.parametrize("root", ["false", "0", "[]", "''", "[1]", "true"])
def test_non_mapping_root_rejected(tmp_path, root):
    path = tmp_path / "config.yaml"
    path.write_text(root, encoding="utf-8")
    with pytest.raises(ValueError, match="root must be a mapping"):
        DynNavConfig.from_yaml(path)


@pytest.mark.parametrize("root", ["", "null", "{}"])
def test_empty_configuration_defaults(tmp_path, root):
    path = tmp_path / "config.yaml"
    path.write_text(root, encoding="utf-8")
    assert DynNavConfig.from_yaml(path) == DynNavConfig()
