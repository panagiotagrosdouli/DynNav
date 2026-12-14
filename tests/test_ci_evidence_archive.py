import base64
import hashlib
import json
import zipfile

import pytest

from scripts.archive_ci_evidence import emit, pack, restore


def test_lossless_roundtrip(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    (tmp_path/"a.txt").write_bytes(b"report\x00")
    (tmp_path/"b.txt").write_text("data")
    emit("test",["a.txt","b.txt"])
    (tmp_path/"log.txt").write_text(capsys.readouterr().out)
    restore("test","log.txt","out.zip")
    with zipfile.ZipFile("out.zip") as z:
        assert z.read("a.txt")==b"report\x00"
        assert z.read("b.txt")==b"data"


def test_reject_missing_and_corrupt(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    with pytest.raises(ValueError,match="missing"):
        pack(["missing"])
    meta={"label":"test","sha256":hashlib.sha256(b"a").hexdigest(),"bytes":1,"files":1,"chunks":1}
    (tmp_path/"log.txt").write_text("CI_EVIDENCE_META "+json.dumps(meta)+"\nCI_EVIDENCE_CHUNK test 0 "+base64.b64encode(b"b").decode())
    with pytest.raises(ValueError,match="checksum"):
        restore("test","log.txt","out.zip")
