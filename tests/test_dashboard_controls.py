"""Every dashboard control must do something, and no control may break its page."""

import importlib.util
from pathlib import Path

import pytest

pytest.importorskip("streamlit")
pytest.importorskip("plotly")
from streamlit.testing.v1 import AppTest  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
CONTROLS = ("slider", "selectbox", "checkbox", "number_input", "radio", "toggle")
INPUTS = {*CONTROLS, "button", "multiselect", "text_input", "text_area", "select_slider", "download_button"}
PAGES = [p for p in sorted((ROOT / "app/pages").glob("*.py")) if p.name[:3] not in ("01_", "16_")]  # these only link

# These act only together with another control or after a button, which their label or page says.
CONDITIONAL = {
    "03_Scenario_Builder": {
        "Preset",
        "Sensor range",
        "Risk weight",
    },  # preset: button; the others: saved for other pages
    "06_Risk_Safety_Lab": {"Minimum clearance (cells)"},  # a limit
    "08_Multi_Robot_Lab": {"Conflict distance"},  # a limit
    "09_Contribution_Explorer": {"Maturity"},  # a filter that may keep the same choice
    "10_Experiment_Studio": {"Episodes", "Risk weight", "Planner", "First seed"},  # button
    "19_Doors_That_Shut": {"How much detour", "South door shuts", "Bay door shuts"},  # may keep the same route
    "C04": {"Return risk threshold"},  # a limit
    "C11": {"VLM confidence", "Maximum waypoint distance (m)"},  # limits
    "C19": {"Example missions"},  # fills the text box
}


def drawn(app) -> tuple:
    """Everything on the page except the controls themselves."""
    found = []

    def walk(block):
        for child in getattr(block, "children", {}).values():
            if getattr(child, "type", "") not in INPUTS and not getattr(child, "children", None):
                found.append(f"{getattr(child, 'type', '')}{getattr(child, 'proto', '')}")
            walk(child)

    walk(app._tree)
    return tuple(found)


def turn(widget, kind: str) -> bool:
    if widget.disabled:
        return False
    if kind in ("slider", "number_input"):
        if isinstance(widget.value, list | tuple):
            return False
        widget.set_value(widget.max if widget.value != widget.max else widget.min)
    elif kind in ("selectbox", "radio"):
        others = [option for option in widget.options if option != widget.value]
        if not others:
            return False
        widget.set_value(others[-1])
    else:
        widget.set_value(not widget.value)
    return True


def check(source: Path, name: str) -> None:
    def fresh():
        return AppTest.from_file(str(source), default_timeout=120).run()

    page = fresh()
    assert not page.exception, page.exception[0].value
    before, silent = drawn(page), []
    for kind in CONTROLS:
        for index in range(len(getattr(page, kind))):
            app = fresh()
            widget = getattr(app, kind)[index]
            if not turn(widget, kind):
                continue
            app.run()
            assert not app.exception, (widget.label, app.exception[0].value)
            if drawn(app) == before and not any(widget.label.startswith(c) for c in CONDITIONAL.get(name, ())):
                silent.append(f"{kind}: {widget.label}")
    assert not silent, silent


@pytest.mark.parametrize("path", PAGES, ids=lambda p: p.stem)
def test_page(path):
    check(path, path.stem)


@pytest.mark.skipif(importlib.util.find_spec("dynnav_dashboard") is None, reason="dashboard is not installed")
@pytest.mark.parametrize("number", range(1, 27))
def test_contribution_panel(number, tmp_path):
    name = f"C{number:02d}"
    script = tmp_path / f"{name}.py"
    script.write_text(
        "import streamlit as st\n"
        "from dynnav_dashboard.contributions import RENDERERS\n"
        "from dynnav_dashboard.measured import measurements\n"
        f"RENDERERS['{name}'](st)\n"
        f"assert measurements('{name}'), 'no kept result'\n"
    )
    check(script, name)
