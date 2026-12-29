"""Export all recorded ROS Image frames from the pinned uncompressed fleet MCAPs.

No generated/interpolated images. GIF times are quantized to 10 ms; MP4
uses a variable frame duration with a final repeated frame to hold the last image.
"""
import argparse
import hashlib
import json
import struct
import subprocess
import tempfile
import zipfile
import zlib
from pathlib import Path

from PIL import Image

RUN = 49300308130
REV = 'f2bd868e22609e954b80ee30cb47f7026350839a'
IDS = {f'C{i:02}' for i in range(1, 27)}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def records(buf, nested=False):
    pos = 0
    while pos < len(buf):
        if pos + 9 > len(buf):
            raise ValueError('truncated MCAP record')
        op, n = struct.unpack_from('<BQ', buf, pos)
        pos += 9
        if pos+n > len(buf):
            raise ValueError('truncated MCAP payload')
        b = buf[pos:pos+n]
        pos += n
        if op == 6:
            if nested or len(b) < 40:
                raise ValueError('invalid MCAP chunk')
            _, _, expanded, crc, compression = struct.unpack_from('<QQQII', b)
            if compression or struct.unpack_from('<Q', b, 32)[0] != expanded or len(b[40:]) != expanded:
                raise ValueError('unsupported compressed or invalid MCAP chunk')
            if crc and zlib.crc32(b[40:]) != crc:
                raise ValueError('MCAP chunk CRC mismatch')
            yield from records(b[40:], True)
        else:
            yield op, b


def image_cdr(data):
    if data[:4] != b'\x00\x01\x00\x00':
        raise ValueError('expected little-endian ROS CDR')
    b = memoryview(data)[4:]
    p = 0

    def u32():
        nonlocal p
        p = (p+3)//4*4
        n = struct.unpack_from('<I', b, p)[0]
        p += 4
        return n

    def string():
        nonlocal p
        n = u32()
        if n < 1 or p+n > len(b) or b[p+n-1] != 0:
            raise ValueError('invalid CDR string')
        s = bytes(b[p:p+n-1]).decode()
        p += n
        return s

    sec, ns = u32(), u32()
    frame = string()
    h, w = u32(), u32()
    enc = string()
    endian = b[p]
    p += 1
    step, length = u32(), u32()
    if enc != 'rgb8' or endian != 0 or not frame or ns >= 1_000_000_000 or (w,h) != (320,240) or step != w*3 or length != step*h or p+length > len(b):
        raise ValueError('unexpected image format')
    return sec*1_000_000_000+ns, bytes(b[p:p+length])


def extract(data):
    magic = b'\x89MCAP0\r\n'
    if not data.startswith(magic) or not data.endswith(magic):
        raise ValueError('invalid MCAP magic')
    channels, frames = {}, {}
    for op,b in records(memoryview(data)[8:-8]):
        if op == 4:
            cid, _, n = struct.unpack_from('<HHI', b)
            channels[cid] = bytes(b[8:8+n]).decode()
        elif op == 5:
            cid = struct.unpack_from('<H', b)[0]
            topic = channels[cid]
            if topic.endswith('/scene_camera'):
                rid = topic.split('/')[2].upper()
                if rid not in IDS:
                    raise ValueError('invalid robot namespace')
                stamp,pixels = image_cdr(bytes(b[22:]))
                frames.setdefault(rid, []).append((stamp,pixels))
    return frames


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('archives', type=Path)
    p.add_argument('--manifest', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a=p.parse_args()
    manifest=json.loads(a.manifest.read_text())
    all_frames={}
    for item in manifest:
        aid=item['id']
        candidates=[a.archives/f'{aid}.zip',a.archives/f'github-actions-artifact-{aid}.zip']
        found=[f for f in candidates if f.is_file()]
        if len(found)!=1:
            raise ValueError(f'expected one archive for {aid}')
        raw=found[0].read_bytes()
        if 'sha256:'+sha(raw)!=item['digest'] or item['workflow_run']['id']!=RUN or item['workflow_run']['head_sha']!=REV:
            raise ValueError(f'archive provenance mismatch {aid}')
        with zipfile.ZipFile(found[0]) as z:
            if z.read('source_revision.txt').decode().strip()!=REV:
                raise ValueError('revision mismatch')
            data=z.read('bag/bag_0.mcap')
        for rid,frames in extract(data).items():
            if rid in all_frames or len(frames)<2 or any(y[0]<=x[0] for x,y in zip(frames,frames[1:], strict=False)):
                raise ValueError(f'duplicate robot or nonmonotonic frames {rid}')
            all_frames[rid]=(aid,sha(data),frames)
    if set(all_frames)!=IDS:
        raise ValueError('incomplete fleet')
    a.out.mkdir(parents=True,exist_ok=True)
    report={'run':RUN,'revision':REV,'scope':'complete recorded observer-camera stream; motion commissioning, not algorithm mission or physical robot','robots':[]}
    for rid,(aid,bag_hash,frames) in sorted(all_frames.items()):
        target=a.out/rid
        target.mkdir(exist_ok=True)
        times=[t for t,_ in frames]
        intervals=[(b-a)/1e9 for a,b in zip(times,times[1:], strict=False)]
        intervals.append(intervals[-1])
        ims=[Image.frombytes('RGB',(320,240),pixels) for _,pixels in frames]
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            lines=['ffconcat version 1.0']
            for i,(im,dt) in enumerate(zip(ims,intervals, strict=False)):
                name=f'{i:05}.png'
                im.save(d/name)
                lines += [f"file '{name}'", 'option framerate 1000', f'duration {dt:.9f}']
            lines += [f"file '{len(ims)-1:05}.png'", 'option framerate 1000']
            (d/'frames.ffconcat').write_text('\n'.join(lines)+'\n')
            subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',str(d/'frames.ffconcat'),'-fps_mode','vfr','-c:v','libx264','-preset','fast','-crf','20','-pix_fmt','yuv420p','-movflags','+faststart',str((target/'simulation.mp4').resolve())],check=True)
        ims[0].save(target/'simulation.gif',save_all=True,append_images=ims[1:],duration=[max(10,round(t*100)*10) for t in intervals],loop=0,optimize=False)
        row={'id':rid,'artifact':aid,'mcap_sha256':bag_hash,'frames':len(frames),'first_sim_ns':times[0],'last_sim_ns':times[-1],'frame_sha256':[sha(pixels) for _,pixels in frames],'mp4_sha256':sha((target/'simulation.mp4').read_bytes()),'gif_sha256':sha((target/'simulation.gif').read_bytes())}
        probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=nb_frames,width,height,duration','-of','json',str(target/'simulation.mp4')]))
        stream=probe['streams'][0]
        if int(stream['nb_frames'])!=len(frames)+1 or (stream['width'],stream['height'])!=(320,240):
            raise ValueError(f'encoded frame count or dimensions mismatch: {rid}')
        (target/'simulation_video.json').write_text(json.dumps(row,indent=2)+'\n')
        report['robots'].append(row)
    if sum(x['frames'] for x in report['robots']) != 896:
        raise ValueError('unexpected recorded scene frame count')
    (a.out/'manifest.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    main()
