"""Compare official user-supplied ZIP members to the pinned MR.CLAM mirror identities."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
from zipfile import ZipFile


def audit_archive(archive, sources):
    report = []
    with ZipFile(archive) as z:
        files = [i for i in z.infolist() if not i.is_dir()]
        for source in sources:
            name = PurePosixPath(source['path']).name
            matches = [i for i in files if PurePosixPath(i.filename).name == name]
            row = dict(name=name, expected_git_blob=source['git_blob'], expected_bytes=source['ascii_bytes'])
            if len(matches) != 1:
                row.update(status='missing_or_ambiguous', matches=len(matches))
            elif matches[0].file_size != source['ascii_bytes']:
                row.update(status='size_mismatch', observed_bytes=matches[0].file_size)
            else:
                data = z.read(matches[0])
                sha = hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()
                row.update(status='exact_match' if sha == source['git_blob'] else 'byte_mismatch',
                           observed_git_blob=sha, observed_sha256=hashlib.sha256(data).hexdigest(), observed_bytes=len(data))
            report.append(row)
    return report


def sha256_file(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for i in (1, 2, 3):
        p.add_argument(f'--dataset{i}', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    root = Path(__file__).resolve().parent.parent / 'results'
    manifest = json.loads((root / 'mrclam_three_way_uncertainty.json').read_text())
    protocol = json.loads((root / 'c02_external_session_protocol_2026-12-13.json').read_text())
    sources = {1: manifest['source_files']}
    for session in (2, 3):
        sources[session] = [dict(s, path=s['paths'][0]) for s in protocol['sources'] if s['session'] == session]
    sessions = []
    for session in (1, 2, 3):
        path = getattr(a, f'dataset{session}')
        if len(sources[session]) != 10 or len({s['path'] for s in sources[session]}) != 10:
            raise ValueError('Expected ten unique source files per session')
        sessions.append(dict(session=session, archive_sha256=sha256_file(path), files=audit_archive(path, sources[session])))
    verified = sum(r['status'] == 'exact_match' for s in sessions for r in s['files'])
    evidence = dict(verified_files=verified, expected_files=30, sessions=sessions,
                    limitations='Byte comparison only. User must establish official acquisition and reuse terms; no independent clock verification. No raw bytes or derived per-window observations exported.')
    with a.out.open('x') as f:
        json.dump(evidence, f, indent=2, allow_nan=False)
        f.write('\n')
    if verified != 30:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
