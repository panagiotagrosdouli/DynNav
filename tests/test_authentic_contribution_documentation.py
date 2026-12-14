"""Keep bilingual contribution evidence synchronized without changing smoke claims."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_bilingual_authentic_status_covers_registered_tracks():
    raw = (ROOT / "docs/authentic_contribution_status.json").read_bytes()
    assert raw == (ROOT / "website/data/authentic-contributions.json").read_bytes()
    rows = json.loads(raw)["contributions"]
    assert [row["id"] for row in rows] == [f"C{i:02d}" for i in range(1, 27)]
    for row in rows:
        directory = ROOT / row["directory"]
        for file, language in (("README.md", "en"), ("README_GR.md", "gr")):
            content = (directory / file).read_text(encoding="utf-8")
            for key in ("purpose", "evidence", "next"):
                assert row[f"{key}_{language}"] in content, (row["id"], key, language)
        if row["evidence_path"]:
            assert (ROOT / row["evidence_path"]).is_file()
