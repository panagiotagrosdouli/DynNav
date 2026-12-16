"""Read-only worker for dedicated C03/C04/C07 simulation evidence.

Consumes one operator-approved JSON task and emits one JSON receipt. No network,
subprocess, extraction, repository write, simulator launch or physical actuation.
Exit 0 means artifact checks passed, NOT that the archived mission passed.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
import math
import os
from pathlib import Path, PurePosixPath
import re
import stat
import struct
import sys
import zipfile
import zlib

MIB = 1024 * 1024
MAX_ARCHIVE = 64 * MIB
MAX_MEMBER = 32 * MIB
MAX_EXPANDED = 128 * MIB
MAX_MEMBERS = 512
MAX_RECORDS = 2_000_000
MAGIC = b'\x89MCAP0\r\n'
KIND = 'dedicated-mcap-audit-v1'
FIELDS = {'task_id', 'kind', 'archive', 'archive_sha256', 'source_revision',
          'run_id', 'artifact_id', 'contribution'}


class AuditError(ValueError):
    pass


class Unsupported(AuditError):
    pass


def require(condition, message):
    if not condition:
        raise AuditError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def matches(value, pattern):
    return isinstance(value, str) and re.fullmatch(pattern, value) is not None


def integer(value):
    return type(value) is int


def strict_json(data):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, 'duplicate JSON key')
            result[key] = value
        return result

    def invalid(_value):
        raise AuditError('nonfinite JSON value')

    def finite_float(value):
        number = float(value)
        require(math.isfinite(number), 'nonfinite JSON value')
        return number

    return json.loads(data, object_pairs_hook=pairs, parse_constant=invalid,
                      parse_float=finite_float)


def validate_task(task):
    require(isinstance(task, dict) and set(task) == FIELDS, 'invalid task fields')
    require(task['kind'] == KIND, 'invalid task kind')
    require(matches(task['task_id'], r'[A-Za-z0-9_-]{1,100}'), 'invalid task ID')
    require(matches(task['archive'], r'[A-Za-z0-9_-]{1,120}\.zip'), 'archive must be a ZIP basename')
    require(matches(task['archive_sha256'], r'[0-9a-f]{64}'), 'invalid archive digest')
    require(matches(task['source_revision'], r'[0-9a-f]{40}'), 'invalid source revision')
    require(matches(task['run_id'], r'[1-9][0-9]{0,19}'), 'invalid run ID')
    require(integer(task['artifact_id']) and task['artifact_id'] > 0, 'invalid artifact ID')
    require(task['contribution'] in ('C03', 'C04', 'C07'), 'unsupported contribution')


def records(data):
    offset = 0
    while offset < len(data):
        require(len(data) - offset >= 9, 'truncated MCAP record header')
        opcode, size = struct.unpack_from('<BQ', data, offset)
        offset += 9
        require(opcode != 0 and size <= len(data) - offset, 'invalid MCAP record framing')
        yield opcode, data[offset:offset + size]
        offset += size


def string(data, offset):
    require(len(data) - offset >= 4, 'truncated MCAP string length')
    size = struct.unpack_from('<I', data, offset)[0]
    offset += 4
    require(size <= len(data) - offset, 'truncated MCAP string')
    return bytes(data[offset:offset + size]).decode('utf-8'), offset + size


def count_mcap(data):
    require(data[:8] == MAGIC and data[-8:] == MAGIC, 'missing MCAP magic')
    counts, channels = Counter(), {}
    chunks = checked_crcs = seen = 0
    ended = footer = False
    last = None

    def consume(opcode, payload, inside_chunk=False):
        nonlocal seen, chunks, checked_crcs
        seen += 1
        require(seen <= MAX_RECORDS, 'MCAP record limit exceeded')
        if opcode == 4:
            require(len(payload) >= 4, 'truncated MCAP channel')
            channel, _schema = struct.unpack_from('<HH', payload)
            topic, end = string(payload, 4)
            _encoding, end = string(payload, end)
            require(len(payload) - end >= 4, 'truncated MCAP channel metadata')
            require(struct.unpack_from('<I', payload, end)[0] == len(payload) - end - 4,
                    'invalid MCAP channel metadata size')
            definition = (topic, digest(payload))
            require(channel not in channels or channels[channel] == definition,
                    'conflicting MCAP channel definition')
            channels[channel] = definition
        elif opcode == 5:
            require(len(payload) >= 22, 'truncated MCAP message')
            channel = struct.unpack_from('<H', payload)[0]
            require(channel in channels, 'MCAP message uses undefined channel')
            counts[channels[channel][0]] += 1
        elif opcode == 6:
            require(not inside_chunk and len(payload) >= 32, 'invalid MCAP chunk')
            _start, _end, size, crc = struct.unpack_from('<QQQI', payload)
            compression, offset = string(payload, 28)
            if compression:
                raise Unsupported('compressed MCAP chunks not supported')
            require(len(payload) - offset >= 8, 'truncated MCAP chunk size')
            length = struct.unpack_from('<Q', payload, offset)[0]
            chunk = payload[offset + 8:]
            require(len(chunk) == length == size, 'MCAP chunk size mismatch')
            chunks += 1
            if crc:
                require(zlib.crc32(chunk) == crc, 'MCAP chunk CRC mismatch')
                checked_crcs += 1
            for child, body in records(chunk):
                require(child in (3, 4, 5), 'unsupported record inside MCAP chunk')
                consume(child, body, True)

    for opcode, payload in records(memoryview(data)[8:-8]):
        require(not footer, 'record after MCAP footer')
        if last is None:
            require(opcode == 1, 'missing MCAP header')
        elif opcode == 1:
            raise AuditError('duplicate MCAP header')
        if opcode == 15:
            require(not ended and len(payload) == 4, 'invalid MCAP DataEnd')
            ended = True
        elif opcode == 2:
            require(ended and len(payload) == 20, 'invalid MCAP footer')
            footer = True
        elif ended:
            require(opcode not in (5, 6), 'message data after MCAP DataEnd')
        else:
            consume(opcode, payload)
        last = opcode
    require(ended and footer and last == 2, 'missing MCAP DataEnd or footer')
    require(bool(counts), 'no MCAP messages')
    return counts, chunks, checked_crcs


def verify_members(z):
    infos = z.infolist()
    require(0 < len(infos) <= MAX_MEMBERS, 'ZIP member limit exceeded')
    require(sum(i.file_size for i in infos) <= MAX_EXPANDED, 'ZIP expanded size limit exceeded')
    names = set()
    for i in infos:
        name = i.filename
        path = PurePosixPath(name)
        require(name and not path.is_absolute() and '\\' not in name and ':' not in name
                and '..' not in path.parts and path.as_posix() == name.rstrip('/'), 'unsafe ZIP member name')
        require(name not in names and i.file_size <= MAX_MEMBER, 'duplicate or oversized ZIP member')
        mode = stat.S_IFMT(i.external_attr >> 16)
        require(mode in (0, stat.S_IFREG, stat.S_IFDIR), 'nonregular ZIP member')
        require(not i.flag_bits & 1, 'encrypted ZIP member')
        require(i.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED), 'unsupported ZIP compression')
        names.add(name)
    require(z.testzip() is None, 'ZIP CRC mismatch')
    return names


def inspect(task, input_root):
    validate_task(task)
    # The scheduler must supply a trusted, read-only input directory. Never extract.
    root = Path(input_root).resolve(strict=True)
    flags = os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_NONBLOCK', 0)
    with os.fdopen(os.open(root / task['archive'], flags), 'rb') as handle:
        info = os.fstat(handle.fileno())
        require(stat.S_ISREG(info.st_mode) and info.st_size <= MAX_ARCHIVE, 'invalid archive size or type')
        require(hashlib.file_digest(handle, 'sha256').hexdigest() == task['archive_sha256'], 'archive SHA-256 mismatch')
        handle.seek(0)
        with zipfile.ZipFile(handle) as z:
            names = verify_members(z)
            require(z.read('source_revision.txt').decode().strip() == task['source_revision'], 'source revision mismatch')
            recording = strict_json(z.read('recording.json'))
            mission = strict_json(z.read('mission/mission.json'))
            video = strict_json(z.read('video_evidence.json'))
            require(mission['id'] == video['contribution'] == task['contribution'], 'contribution mismatch')
            require(video['source_revision'] == task['source_revision'] and video['run_id'] == task['run_id'], 'video provenance mismatch')
            for report in (recording, mission, video):
                require(integer(report['physical_robot_trials']) and report['physical_robot_trials'] == 0, 'physical trial claim not supported')
            require(type(mission['passed']) is bool and type(recording['passed']) is bool, 'invalid mission status')
            rc = recording['mission_returncode']
            require(integer(rc) and integer(video['experiment_exit_code']) and rc == video['experiment_exit_code'], 'return code mismatch')
            require(mission['passed'] == recording['passed'] == (rc == 0), 'contradictory mission status')
            bag = recording['bag']
            expected = bag['topic_counts']
            require(isinstance(expected, dict) and expected and all(isinstance(k, str) and integer(v) and v > 0 for k, v in expected.items()), 'invalid topic counts')
            require(integer(bag['message_count']) and sum(expected.values()) == bag['message_count'], 'invalid total count')
            hashes = bag['mcap_sha256']
            require(isinstance(hashes, dict) and hashes, 'missing MCAP hashes')
            require(all(matches(k, r'[A-Za-z0-9_-]+\.mcap') for k in hashes), 'invalid MCAP filename')
            require({f'bag/{k}' for k in hashes} == {n for n in names if n.startswith('bag/') and n.endswith('.mcap')}, 'MCAP inventory mismatch')
            require(digest(z.read('bag/metadata.yaml')) == bag['metadata_sha256'], 'metadata hash mismatch')
            counts, chunks, crcs = Counter(), 0, 0
            for name, sha in hashes.items():
                data = z.read(f'bag/{name}')
                require(digest(data) == sha, 'MCAP hash mismatch')
                c, n, k = count_mcap(data)
                counts.update(c)
                chunks += n
                crcs += k
            require(dict(counts) == expected, 'recorded topic counts mismatch')
            videos = video['sha256']
            require(isinstance(videos, dict) and set(videos) == {'mission.mp4', 'preview.gif', 'video_metadata.json', 'windows.txt'}, 'invalid video inventory')
            for name, sha in videos.items():
                require(digest(z.read(name)) == sha, 'video file hash mismatch')
        handle.seek(0)
        require(hashlib.file_digest(handle, 'sha256').hexdigest() == task['archive_sha256'], 'archive changed during audit')
    return {'task_id': task['task_id'], 'kind': KIND, 'integrity_status': 'verified',
            'source_revision': task['source_revision'], 'run_id': task['run_id'],
            'artifact_id': task['artifact_id'], 'artifact_id_scope': 'operator-supplied; not independently queried',
            'archive_sha256': task['archive_sha256'], 'contribution': task['contribution'],
            'reported_mission_passed': mission['passed'], 'reported_mission_returncode': rc,
            'message_count': sum(counts.values()), 'topic_counts': dict(sorted(counts.items())),
            'mcap_chunks': chunks, 'mcap_chunks_with_verified_crc': crcs,
            'internal_hashes_verified': 1 + len(hashes) + len(videos),
            'scientific_validation': 'not_assessed', 'physical_validation': 'not_assessed',
            'scope': 'ZIP CRC, archive/source provenance, internal hashes and uncompressed MCAP record counts; no CDR, YAML semantic or video playback validation'}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input-root', required=True)
    parser.add_argument('--task', type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        with args.task.open('rb') as handle:
            data = handle.read(8193)
        require(len(data) <= 8192, 'task size limit exceeded')
        result = inspect(strict_json(data), args.input_root)
        code = 0
    except Unsupported as exc:
        result, code = {'integrity_status': 'unsupported', 'reason': str(exc)}, 3
    except AuditError as exc:
        result, code = {'integrity_status': 'rejected', 'reason': str(exc)}, 2
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RuntimeError, EOFError, struct.error, zipfile.BadZipFile, zlib.error, NotImplementedError):
        result, code = {'integrity_status': 'rejected', 'reason': 'invalid or unreadable task/archive'}, 2
    print(json.dumps(result, sort_keys=True, allow_nan=False))
    return code


if __name__ == '__main__':
    sys.exit(main())
