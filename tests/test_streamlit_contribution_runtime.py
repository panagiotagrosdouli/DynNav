"""Exercise each registered contribution via the actual dashboard selector."""
import os
from pathlib import Path

import pytest

pytest.importorskip("streamlit")
pytest.importorskip("plotly")
pytest.importorskip("networkx")
from streamlit.testing.v1 import AppTest
from dynnav_dashboard.registry import load_contribution_registry

ROOT = Path(__file__).resolve().parents[1]
ITEMS = load_contribution_registry()
SHARD = os.environ.get("DYNNAV_RENDERER_SHARD")
if SHARD is not None:
    ITEMS = [item for index, item in enumerate(ITEMS) if index % 4 == int(SHARD)]


@pytest.mark.parametrize("item", ITEMS, ids=[item.id for item in ITEMS])
def test_contribution_renderer(item):
    app = AppTest.from_file(str(ROOT / "app/dashboard.py"), default_timeout=90).run()
    selector = next(widget for widget in app.selectbox if widget.label == "Choose contribution")
    selector.set_value(item.id).run()
    assert not app.exception, [str(value.value) for value in app.exception]
    assert not app.error, [str(value.value) for value in app.error]
    assert any(item.id in value.value for value in app.markdown)
