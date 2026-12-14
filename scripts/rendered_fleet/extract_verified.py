"""Rebuild fleet evidence from GitHub ZIPs. Run from repository root."""
import hashlib
import io
import json
import sys
import zipfile
from pathlib import Path
import yaml
from PIL import Image
from mcap.reader import make_reader

RUN = 49300308130
REV = 'f2bd868e22609e954b80ee30cb47f7026350839a'


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def extract(root):
    manifest = json.loads(Path('robots/rendered_archives.json').read_text())
    seen = set()
    for entry in manifest:
        raw = (root / f"{entry['id']}.zip").read_bytes()
        check('sha256:'+digest(raw)==entry['digest'], 'archive hash')
        z = zipfile.ZipFile(io.BytesIO(raw))
        report = json.loads(z.read('report.json'))
        check(report['source_revision']==REV==z.read('source_revision.txt').decode().strip()
              and entry['workflow_run']['id']==RUN and entry['workflow_run']['head_sha']==REV,
              'wrong source')
        scenes = json.loads(z.read('scene_report.json'))['robots']
        bag = yaml.safe_load(z.read('bag/metadata.yaml'))['rosbag2_bagfile_information']
        mcap = z.read('bag/bag_0.mcap')
        counts = {}
        for _,channel,_ in make_reader(io.BytesIO(mcap),validate_crcs=True).iter_messages():
            counts[channel.topic] = counts.get(channel.topic,0)+1
        check(sum(counts.values())==bag['message_count'],'bag message count')
        for item in bag['topics_with_message_count']:
            check(counts.get(item['topic_metadata']['name'],0)==item['message_count'],'topic count')
        for row in report['robots']:
            rid = row['id']
            check(rid not in seen and row['valid'] and report['render_sensors_required'],rid)
            seen.add(rid)
            folder = next(Path('contributions').glob(rid[1:]+'_*/robot'))
            records = scenes[rid]
            images = []
            for frame in records:
                data = z.read(frame['path'])
                check(digest(data)==frame['sha256'],frame['path'])
                images.append(Image.open(io.BytesIO(data)).convert('RGB'))
            times = [f['sim_time_s'] for f in records]
            check(len(set(times))==len(times) and times==sorted(times) and len(times)>1,rid)
            durations = [round(100*(b-a))*10 for a,b in zip(times,times[1:])]+[1000]
            images[0].save(folder/'rendered.gif',save_all=True,append_images=images[1:],
                           loop=0,duration=durations,disposal=2)
            (folder/'rendered.png').write_bytes(data)
            (folder/'rendered.csv').write_bytes(z.read(rid+'_ground_truth.csv').replace(b'\r\n',b'\n'))
            info = dict(run=RUN,revision=REV,artifact=entry['id'],digest=entry['digest'],
                        frames=records,commissioning=row,bag_messages=bag['message_count'],
                        mcap_sha256=digest(mcap),topics={k:v for k,v in counts.items()
                        if '/'+rid.lower()+'/' in k},duration_ns=bag['duration']['nanoseconds'])
            (folder/'rendered.json').write_text(json.dumps(info,indent=2)+'\n')
    check(seen=={f'C{i:02}' for i in range(1,27)},'incomplete fleet')


if __name__=='__main__':
    extract(Path(sys.argv[1]))
