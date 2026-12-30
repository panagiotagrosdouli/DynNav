"""Check built evidence pages; this does not execute scientific experiments."""
from __future__ import annotations

import json
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "docs/audits/REAL_DATA_REPLAY_2026-12-15.json"
REPO = "https://github.com/panagiotagrosdouli/DynNav"


class Document(HTMLParser):
    def __init__(self, source: str):
        super().__init__(convert_charrefs=True)
        self.links: set[str] = set()
        self.parts: list[str] = []
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            href = dict(attrs).get("href")
            if href:
                self.links.add(href)

    def handle_data(self, data):
        self.parts.append(data)


def verify(source: str, track: dict, date: str) -> None:
    doc = Document(source)
    content = " ".join(doc.parts)
    for expected in (track["id"], track["dataset"], track["scope"], track["remaining_gate"], date):
        if expected not in content:
            raise AssertionError(f"{track['id']}: missing displayed evidence: {expected}")
    for href in (
        f"{REPO}/actions/runs/{track['run_id']}",
        f"{REPO}/blob/main/{track['retained_report']}",
    ):
        if href not in doc.links:
            raise AssertionError(f"{track['id']}: missing evidence link: {href}")


def main() -> None:
    audit = json.loads(AUDIT.read_text(encoding="utf-8"))
    home = Document((ROOT / ".web-dist/index.html").read_text(encoding="utf-8"))
    for track in audit["tracks"]:
        rid = track["id"]
        website = ROOT / ".web-dist/contributions" / f"{rid}.html"
        if not website.is_file():
            website = ROOT / ".web-dist/contributions" / rid / "index.html"
        verify(website.read_text(encoding="utf-8"), track, audit["date"])
    for rid in ("C00", "C27"):
        if f"/DynNav/contributions/{rid}" not in home.links:
            raise AssertionError(f"Missing research home link: {rid}")
    print("Verified 28 static research pages.")


if __name__ == "__main__":
    main()
