import struct
import zlib
from pathlib import Path
import pytest
from extract_verified import archive_file, uncompressed_mcap_counts

MAGIC = b'\x89MCAP0\r\n'

def record(op, payload):
    return struct.pack('<BQ',op,len(payload))+payload


def bag(*, topic=b'/test', bad_crc=False, compression=b'', unknown=False):
    channel = record(4,struct.pack('<HHI',1,0,len(topic))+topic+struct.pack('<II',0,0))
    message = record(5,struct.pack('<HIQQ',2 if unknown else 1,0,1,1))
    payload = channel+message
    crc = zlib.crc32(payload) ^ int(bad_crc)
    chunk = struct.pack('<QQQII',1,1,len(payload),crc,len(compression))+compression+struct.pack('<Q',len(payload))+payload
    return MAGIC+record(6,chunk)+MAGIC


def test_counts():
    assert uncompressed_mcap_counts(bag()) == {'/test':1}

@pytest.mark.parametrize('kwargs,reason', [({'bad_crc':True},'CRC'),({'compression':b'zstd'},'compressed'),({'unknown':True},'unknown message channel')])
def test_invalid(kwargs,reason):
    with pytest.raises(ValueError,match=reason):
        uncompressed_mcap_counts(bag(**kwargs))


def test_truncated():
    with pytest.raises(ValueError,match='truncated'):
        uncompressed_mcap_counts(MAGIC+struct.pack('<BQ',5,100)+b'x'+MAGIC)


def test_archive_identity(tmp_path):
    a=tmp_path/'1.zip'; a.touch()
    assert archive_file(tmp_path,1)==a
    (tmp_path/'github-actions-artifact-1.zip').touch()
    with pytest.raises(ValueError,match='exactly one'):
        archive_file(tmp_path,1)
