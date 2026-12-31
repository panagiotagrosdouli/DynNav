"""Every dashboard page opens from the main app without an error."""

from pathlib import Path

import pytest

testing = pytest.importorskip("streamlit.testing.v1")
APP = Path(__file__).resolve().parents[1] / "app"
PAGES = sorted(p.name for p in (APP / "pages").glob("*.py"))


@pytest.mark.parametrize("page", PAGES)
def test_page_opens(page):
    app = testing.AppTest.from_file(str(APP / "dashboard.py"), default_timeout=120).run()
    app.switch_page(f"pages/{page}").run()
    assert not app.exception, [e.message for e in app.exception]
