"""Acquire/verify official LILocBench bytes. Never silently accept a first download."""
import argparse
import hashlib
import json
from pathlib import Path
import re
from urllib.request import urlopen
from shutil import copyfileobj

ROOT=Path(__file__).resolve().parents[1]
REGISTRY=ROOT/'docs/lilocbench_common_sources.json'


def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):
            h.update(b)
    return h.hexdigest(),path.stat().st_size


def verified_files(root, manifest):
    expected=json.loads(REGISTRY.read_text())
    actual=json.loads(Path(manifest).read_text())
    if actual.get('status')!='reviewed_frozen' or not actual.get('review_note'):
        raise ValueError('independently reviewed frozen manifest required')
    if set(actual['files'])!=set(expected['files']):
        raise ValueError('incomplete source manifest')
    paths={}
    for name,e in expected['files'].items():
        v=actual['files'][name]
        if v['uri']!=e['uri'] or v['local']!=e['local'] or v['role']!=e['role']:
            raise ValueError('source metadata changed: '+name)
        sha=v.get('sha256'); size=v.get('bytes')
        if not isinstance(sha,str) or not re.fullmatch('[0-9a-f]{64}',sha):
            raise ValueError('unpinned source: '+name)
        if not isinstance(size,int) or isinstance(size,bool) or size<=0:
            raise ValueError('unpinned byte count: '+name)
        if e['sha256'] is not None and sha!=e['sha256']:
            raise ValueError('historical digest mismatch: '+name)
        if e['bytes'] is not None and size!=e['bytes']:
            raise ValueError('historical size mismatch: '+name)
        p=Path(root)/e['local']
        if digest(p)!=(sha,size): raise ValueError('file identity mismatch: '+name)
        paths[name]=p
    return paths


def acquire(root, candidate):
    expected=json.loads(REGISTRY.read_text())
    root.mkdir(parents=True,exist_ok=True)
    for name,v in expected['files'].items():
        p=root/v['local']; tmp=p.with_suffix(p.suffix+'.partial')
        downloaded=not p.exists()
        try:
            if downloaded:
                with urlopen(v['uri'],timeout=180) as src,tmp.open('wb') as dst:
                    copyfileobj(src,dst)
            local=tmp if downloaded else p
            sha,n=digest(local)
            if n<=0 or (v['sha256'] is not None and sha!=v['sha256']) or (v['bytes'] is not None and n!=v['bytes']):
                raise ValueError('unexpected bytes: '+name)
            with local.open('rb') as f:
                first=f.readline(4096)
            if (name.endswith('_bag') and not first.startswith(b'#ROSBAG V2.0')) or (name.endswith('_gt') and len(first.split())!=8):
                raise ValueError('unexpected source format: '+name)
            if downloaded: tmp.replace(p)
            v.update(sha256=sha,bytes=n)
        finally:
            tmp.unlink(missing_ok=True)
    expected['status']='candidate_first_acquisition_review_required'
    candidate.parent.mkdir(parents=True,exist_ok=True)
    candidate.write_text(json.dumps(expected,indent=2)+'\n')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=['acquire','verify'])
    p.add_argument('--root',type=Path,required=True)
    p.add_argument('--manifest',type=Path,required=True)
    a=p.parse_args()
    if a.mode=='acquire':
        if a.manifest.resolve()==REGISTRY.resolve() or a.manifest.exists():
            p.error('candidate output must be new; never overwrite frozen pins')
        acquire(a.root,a.manifest)
        print('Candidate hashes only; independent acquisition and review required before replay.')
    else:
        verified_files(a.root,a.manifest)
        print('All source byte identities verified; not a scientific/physical validation.')


if __name__=='__main__': main()
