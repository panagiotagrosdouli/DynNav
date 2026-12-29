"""Verify and rebuild the original rendered fleet evidence from GitHub ZIPs.

Usage: python scripts/rendered_fleet/extract_verified.py ZIP_DIR [--verify-only]
ZIP_DIR accepts either ID.zip or github-actions-artifact-ID.zip.
The checked-in manifest pins the original workflow run and ZIP digests.
"""
import argparse
import csv
import hashlib
import io
import json
import math
import struct
import zipfile
import zlib
from collections import Counter
from pathlib import Path

import yaml
from PIL import Image

RUN = 49300308130
REV = 'f2bd868e22609e954b80ee30cb47f7026350839a'
IDS = {f'C{i:02}' for i in range(1, 27)}


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def uncompressed_mcap_counts(data):
    """Independent reader for uncompressed MCAP chunks only; fail closed on others."""
    magic = b'\x89MCAP0\r\n'
    check(data.startswith(magic) and data.endswith(magic), 'MCAP magic')
    channels, counts = {}, Counter()

    def records(buf, nested=False):
        pos = 0
        while pos < len(buf):
            check(len(buf)-pos >= 9, 'truncated record header')
            op, size = struct.unpack_from('<BQ', buf, pos)
            pos += 9
            check(size <= len(buf)-pos, 'truncated record')
            body = buf[pos:pos+size]
            pos += size
            if op == 4:
                check(len(body) >= 8, 'truncated channel')
                channel, _, n = struct.unpack_from('<HHI', body)
                check(8+n <= len(body), 'truncated topic')
                topic = bytes(body[8:8+n]).decode()
                check(channel not in channels or channels[channel] == topic, 'channel redefinition')
                channels[channel] = topic
            elif op == 5:
                check(len(body) >= 22, 'truncated message')
                channel = struct.unpack_from('<H', body)[0]
                check(channel in channels, 'unknown message channel')
                counts[channels[channel]] += 1
            elif op == 6:
                check(not nested and len(body) >= 40, 'invalid chunk')
                _, _, expanded, crc, n = struct.unpack_from('<QQQII', body)
                check(n == 0, 'compressed MCAP requires the mcap package')
                length = struct.unpack_from('<Q', body, 32)[0]
                payload = body[40:]
                check(length == expanded == len(payload), 'chunk size mismatch')
                check(not crc or zlib.crc32(payload) == crc, 'chunk CRC mismatch')
                records(payload, True)
    records(memoryview(data)[8:-8])
    return dict(counts)


def mcap_counts(data):
    try:
        from mcap.reader import make_reader
    except ImportError:
        return uncompressed_mcap_counts(data)
    counts = Counter()
    for _, channel, _ in make_reader(io.BytesIO(data), validate_crcs=True).iter_messages():
        counts[channel.topic] += 1
    return dict(counts)


def archive_file(root, aid):
    candidates = [root/f'{aid}.zip', root/f'github-actions-artifact-{aid}.zip']
    matches = [p for p in candidates if p.is_file()]
    check(len(matches) == 1, f'expected exactly one ZIP for {aid}')
    return matches[0]


def verify(root, manifest):
    """Validate every archive before allowing any repository evidence writes."""
    check(len(manifest) == 7 and len({e['id'] for e in manifest}) == 7, 'expected seven unique archives')
    robots, archives = {}, []
    for entry in manifest:
        aid = entry['id']
        raw = archive_file(root, aid).read_bytes()
        check('sha256:'+digest(raw) == entry['digest'], f'{aid} archive hash')
        check(entry['workflow_run']['id'] == RUN and entry['workflow_run']['head_sha'] == REV, 'wrong workflow source')
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            check(len(z.namelist()) == len(set(z.namelist())), 'duplicate ZIP members')
            report = json.loads(z.read('report.json'))
            check(report['source_revision'] == REV == z.read('source_revision.txt').decode().strip(), 'wrong source revision')
            check(report['render_sensors_required'] and not report['failure'] and report['physical_robot_trials'] == 0, 'commissioning failed or wrong scope')
            scenes = json.loads(z.read('scene_report.json'))['robots']
            rows = report['robots']
            check(len(rows) == len(scenes) and {r['id'] for r in rows} == set(scenes), 'scene/report robot mismatch')
            bag = yaml.safe_load(z.read('bag/metadata.yaml'))['rosbag2_bagfile_information']
            check(bag['storage_identifier'] == 'mcap' and bag['relative_file_paths'] == ['bag_0.mcap'], 'unexpected bag layout')
            mcap = z.read('bag/bag_0.mcap')
            counts = mcap_counts(mcap)
            items = bag['topics_with_message_count']
            expected = {i['topic_metadata']['name']: i['message_count'] for i in items}
            check(len(expected) == len(items) and counts == {k:v for k,v in expected.items() if v}, 'bag topic counts disagree')
            check(sum(counts.values()) == bag['message_count'] == bag['files'][0]['message_count'], 'bag total disagrees')
            check(bag['duration']['nanoseconds'] > 0, 'invalid bag duration')
            archives.append(dict(id=aid, digest=entry['digest'], mcap_sha256=digest(mcap), messages=bag['message_count'], gazebo=z.read('gazebo_versions.txt').decode().strip(), robots=sorted(scenes)))
            for row in rows:
                rid = row['id']
                check(rid in IDS and rid not in robots and row['valid'] and row['physical_robot_trials'] == 0, rid)
                frames = scenes[rid]
                times = [f['sim_time_s'] for f in frames]
                check(len(times) >= 2 and all(math.isfinite(t) for t in times) and all(a<b for a,b in zip(times,times[1:], strict=False)), rid+' timestamps')
                check(len({f['path'] for f in frames}) == len(frames) and frames[-1]['path'] == rid+'_scene_final.png', rid+' frame identity')
                images, pngs = [], []
                for frame in frames:
                    name = frame['path']
                    check(name.startswith(rid+'_scene_') and '/' not in name and name.endswith('.png'), 'unexpected frame path')
                    data = z.read(name)
                    check(digest(data) == frame['sha256'], name+' hash')
                    with Image.open(io.BytesIO(data)) as im:
                        check(im.format == 'PNG' and im.size == (frame['width'],frame['height']), name+' dimensions')
                        images.append(im.convert('RGB'))
                    pngs.append(data)
                trace = z.read(rid+'_ground_truth.csv').replace(b'\r\n',b'\n')
                points = list(csv.DictReader(io.StringIO(trace.decode())))
                check(len(points) == row['world_pose_samples'] and len(points)>1, rid+' trajectory count')
                tt = [float(p['sim_time_s']) for p in points]
                check(all(math.isfinite(float(p[k])) for p in points for k in ('sim_time_s','x_m','y_m','yaw_rad','speed_m_s')), rid+' invalid trace')
                check(all(a<b for a,b in zip(tt,tt[1:], strict=False)), rid+' nonmonotonic trace')
                topics = {k:v for k,v in counts.items() if k.startswith('/model/'+rid.lower()+'/')}
                check(all(topics.get('/model/'+rid.lower()+'/'+s,0)>0 for s in ('scene_camera','ground_truth','odometry','imu','cmd_vel')), rid+' missing required topic')
                info = dict(run=RUN,revision=REV,artifact=aid,digest=entry['digest'],frames=frames,commissioning=row,bag_messages=bag['message_count'],mcap_sha256=digest(mcap),topics=topics,duration_ns=bag['duration']['nanoseconds'])
                robots[rid] = (info, images, pngs, trace)
    check(set(robots) == IDS, 'incomplete fleet')
    return robots, sorted(archives,key=lambda a:a['id'])


def extract(root, *, repo=Path('.'), verify_only=False, output=None):
    manifest = json.loads((repo/'robots/rendered_archives.json').read_text())
    robots, archives = verify(root, manifest)
    if not verify_only:
        folders = {}
        for rid in sorted(robots):
            matches = list((repo/'contributions').glob(rid[1:]+'_*/robot'))
            check(len(matches) == 1, rid+' robot directory mismatch')
            folders[rid] = matches[0]
        for rid,(info,images,pngs,trace) in robots.items():
            folder = folders[rid]
            times = [f['sim_time_s'] for f in info['frames']]
            durations = [max(10,round(100*(b-a))*10) for a,b in zip(times,times[1:], strict=False)]+[1000]
            images[0].save(folder/'rendered.gif',save_all=True,append_images=images[1:],loop=0,duration=durations,disposal=2)
            (folder/'rendered.png').write_bytes(pngs[-1])
            (folder/'rendered.csv').write_bytes(trace)
            (folder/'rendered.json').write_text(json.dumps(info,indent=2)+'\n')
    result = dict(run=RUN,revision=REV,archives=archives,robots=len(robots),frames=sum(len(v[0]['frames']) for v in robots.values()),messages=sum(a['messages'] for a in archives),physical_robot_trials=0)
    if output is not None:
        output.write_text(json.dumps(result,indent=2)+'\n')
    return result


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('zip_dir',type=Path)
    p.add_argument('--repo',type=Path,default=Path('.'))
    p.add_argument('--verify-only',action='store_true')
    p.add_argument('--output',type=Path)
    a = p.parse_args()
    print(json.dumps(extract(a.zip_dir,repo=a.repo,verify_only=a.verify_only,output=a.output),indent=2))
