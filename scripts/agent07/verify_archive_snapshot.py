"""Check that retained archive evidence describes the exact bytes that were hashed.
Synthetic local fixtures, no real experiment or service modified.
Run from an isolated checkout of the candidate: PYTHONPATH=. python verifier.py
"""
import hashlib
import tempfile
import zipfile
from pathlib import Path
from unittest.mock import patch

from orchestrator import worker


def make_archive(path, member, payload):
    with zipfile.ZipFile(path, 'w') as archive:
        archive.writestr(member, payload)
    return path.read_bytes()


def verify():
    results = []
    for case in ('stable', 'wrong_hash', 'atomic_replacement', 'in_place_update'):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / 'retained.zip'
            original = make_archive(path, 'original.txt', b'original evidence')
            replacement_path = root / 'updated.zip'
            replacement = make_archive(replacement_path, 'updated.txt', b'new evidence')
            wanted = hashlib.sha256(original).hexdigest()
            expected_members = {'original.txt': hashlib.sha256(b'original evidence').hexdigest()}
            original_digest = worker.digest
            first = True

            def digest_then_update(stream):
                nonlocal first
                value = original_digest(stream)
                if first:
                    first = False
                    if case == 'atomic_replacement':
                        replacement_path.replace(path)
                    elif case == 'in_place_update':
                        path.write_bytes(replacement)
                return value

            try:
                with patch.object(worker, 'digest', side_effect=digest_then_update):
                    result = worker.archive_audit(root, {'path': path.name,
                        'sha256': '0' * 64 if case == 'wrong_hash' else wanted})
                ok = case != 'wrong_hash' and result['sha256'] == wanted and result['members'] == expected_members
                detail = f"sha_matches={result['sha256'] == wanted}; members={sorted(result['members'])}"
            except (ValueError, zipfile.BadZipFile) as exc:
                ok = case != 'stable'
                detail = f'rejected: {type(exc).__name__}'
            results.append(ok)
            print(f"{'PASS' if ok else 'FAIL'} {case}: {detail}")
    print(f'{sum(results)}/{len(results)} archive identity checks passed')
    return int(not all(results))


if __name__ == '__main__':
    raise SystemExit(verify())
