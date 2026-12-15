"""Execute default Streamlit pages; health checks alone do not render Python."""

from pathlib import Path

import pytest

pytest.importorskip("streamlit")
pytest.importorskip("plotly")
pytest.importorskip("networkx")
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
PAGES = sorted((ROOT / "app/pages").glob("*.py"))


@pytest.mark.parametrize("page", [None, *PAGES], ids=["dashboard", *[p.stem for p in PAGES]])
def test_default_page_renders(page):
    app = AppTest.from_file(str(ROOT / "app/dashboard.py"), default_timeout=60)
    if page is not None:
        app.switch_page("pages/" + page.name)
    app.run()
    assert not app.exception, [str(item.value) for item in app.exception]
    assert not app.error, [str(item.value) for item in app.error]
