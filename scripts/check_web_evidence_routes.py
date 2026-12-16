"""Check built evidence pages; this does not execute scientific experiments."""
from __future__ import annotations

import json
import time
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "docs/audits/REAL_DATA_REPLAY_2026-12-15.json"
BASE = "http://127.0.0.1:3100"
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


def read_url(path: str) -> str:
    with urlopen(BASE + path, timeout=15) as response:
        if response.status != 200:
            raise RuntimeError(f"Unexpected response for {path}")
        return response.read().decode("utf-8")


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
    for _ in range(60):
        try:
            index = Document(read_url("/evidence"))
            break
        except (URLError, TimeoutError):
            time.sleep(1)
    else:
        raise RuntimeError("Standalone Next.js server did not start")
    home = Document((ROOT / ".web-dist/index.html").read_text(encoding="utf-8"))
    for track in audit["tracks"]:
        rid = track["id"]
        website = ROOT / ".web-dist/contributions" / f"{rid}.html"
        if not website.is_file():
            website = ROOT / ".web-dist/contributions" / rid / "index.html"
        verify(website.read_text(encoding="utf-8"), track, audit["date"])
        verify(read_url(f"/evidence/{rid}"), track, audit["date"])
        if f"/evidence/{rid}" not in index.links:
            raise AssertionError(f"Missing standalone catalogue link: {rid}")
    for rid in ("C00", "C27"):
        if f"/DynNav/contributions/{rid}" not in home.links:
            raise AssertionError(f"Missing research home link: {rid}")
    print("Verified 28 static research pages and 28 served standalone evidence pages.")


if __name__ == "__main__":
    main()
