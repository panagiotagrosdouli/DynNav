"""Lossless bounded CI report retention in job logs, independent of artifact quota.

Only regenerable reports and small complete bundles are eligible. A missing file,
oversize archive, or roundtrip failure fails the retention step. Scientific checks
are never downgraded. Recover with --restore from downloaded plain-text job logs.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import io
import json
import os
import re
import zipfile
from pathlib import Path

MAX_COMPRESSED = 2 * 1024 * 1024
CHUNK = 8000


def pack(paths):
    files = {}
    root = Path.cwd().resolve()
    for arg in paths:
        path = Path(arg)
        if not path.exists():
            raise ValueError(f"missing retention input: {path}")
        members = sorted(path.rglob("*")) if path.is_dir() else [path]
        for member in members:
            if member.is_symlink():
                raise ValueError(f"symlink not supported: {member}")
            if member.is_file():
                files[member.resolve().relative_to(root).as_posix()] = member.read_bytes()
    if not files:
        raise ValueError("empty retention input")
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name, data in sorted(files.items()):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    data = out.getvalue()
    if len(data) > MAX_COMPRESSED:
        raise ValueError(f"bundle {len(data)} bytes exceeds log retention bound {MAX_COMPRESSED}")
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        if {name: z.read(name) for name in z.namelist()} != files:
            raise RuntimeError("archive roundtrip failed")
    return data, len(files)


def emit(label, paths):
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", label):
        raise ValueError("invalid bundle label")
    data, count = pack(paths)
    encoded = base64.b64encode(data).decode("ascii")
    chunks = [encoded[i:i+CHUNK] for i in range(0, len(encoded), CHUNK)]
    digest = hashlib.sha256(data).hexdigest()
    meta = {"label":label,"sha256":digest,"bytes":len(data),"files":count,"chunks":len(chunks)}
    print("CI_EVIDENCE_META "+json.dumps(meta,sort_keys=True),flush=True)
    for i,chunk in enumerate(chunks):
        print(f"CI_EVIDENCE_CHUNK {label} {i} {chunk}",flush=True)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as handle:
            handle.write(f"\n- {label}: verified lossless log bundle ({count} files, {len(data)} bytes, SHA-256 `{digest}`). "
                         "Artifact mirror unavailable; recover using scripts/archive_ci_evidence.py --restore.\n")
    print(f"Verified log archive {label}: {count} files, {len(data)} bytes, SHA-256 {digest}",flush=True)


def restore(label, log, output):
    meta = None
    chunks = {}
    for line in Path(log).read_text(encoding="utf-8").splitlines():
        if "CI_EVIDENCE_META {" in line:
            item = json.loads(line.split("CI_EVIDENCE_META ",1)[1])
            if item["label"] == label:
                if meta is not None:
                    raise ValueError("multiple matching bundle manifests")
                meta = item
        match = re.search(r"CI_EVIDENCE_CHUNK ([A-Za-z0-9_-]+) (\d+) ([A-Za-z0-9+/=]+)$",line)
        if match and match[1] == label:
            index = int(match[2])
            if index in chunks:
                raise ValueError("duplicate chunk")
            chunks[index] = match[3]
    if meta is None or sorted(chunks) != list(range(meta["chunks"])):
        raise ValueError("missing bundle metadata or chunks")
    data = base64.b64decode("".join(chunks[i] for i in range(meta["chunks"])), validate=True)
    if len(data) != meta["bytes"] or hashlib.sha256(data).hexdigest() != meta["sha256"]:
        raise ValueError("bundle checksum mismatch")
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        if z.testzip() is not None or len(z.namelist()) != meta["files"]:
            raise ValueError("archive integrity check failed")
    Path(output).write_bytes(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--label",required=True)
    parser.add_argument("--restore",nargs=2,metavar=("LOG","ZIP"))
    parser.add_argument("paths",nargs="*")
    args = parser.parse_args()
    if args.restore:
        restore(args.label,*args.restore)
    else:
        emit(args.label,args.paths)


if __name__ == "__main__":
    main()
