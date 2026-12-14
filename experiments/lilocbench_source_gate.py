"""Acquire, compare and verify official LILocBench bytes; no first-download trust."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
from urllib.request import urlopen
from shutil import copyfileobj

ROOT=Path(__file__).resolve().parents[1]
REGISTRY=ROOT/'docs/lilocbench_common_sources.json'
CANDIDATE='candidate_first_acquisition_review_required'
FROZEN='reviewed_frozen'


def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):
            h.update(b)
    return h.hexdigest(),path.stat().st_size


def valid_sha(s):
    return isinstance(s,str) and re.fullmatch('[0-9a-f]{64}',s) is not None


def check_files(root, actual):
    expected=json.loads(REGISTRY.read_text())
    if any(actual.get(k)!=expected[k] for k in ('dataset','source','license','citation')):
        raise ValueError('dataset identity changed')
    if set(actual['files'])!=set(expected['files']):
        raise ValueError('incomplete source manifest')
    paths={}
    for name,e in expected['files'].items():
        v=actual['files'][name]
        if any(v[k]!=e[k] for k in ('uri','local','role')):
            raise ValueError('source metadata changed: '+name)
        sha=v.get('sha256'); size=v.get('bytes')
        if not valid_sha(sha): raise ValueError('unpinned source: '+name)
        if type(size) is not int or size<=0: raise ValueError('unpinned byte count: '+name)
        if e['sha256'] is not None and sha!=e['sha256']: raise ValueError('historical digest mismatch: '+name)
        if e['bytes'] is not None and size!=e['bytes']: raise ValueError('historical size mismatch: '+name)
        p=Path(root)/e['local']
        if digest(p)!=(sha,size): raise ValueError('file identity mismatch: '+name)
        paths[name]=p
    return paths


def verified_files(root, manifest):
    actual=json.loads(Path(manifest).read_text())
    note=actual.get('review_note'); candidates=actual.get('candidate_manifest_sha256')
    if actual.get('status')!=FROZEN or not isinstance(note,str) or not note.strip() or not isinstance(candidates,list) or len(candidates)!=2 or not all(valid_sha(s) for s in candidates):
        raise ValueError('reviewed two-acquisition manifest required')
    return check_files(root,actual)


def first_record_ok(path,name):
    with path.open('rb') as f:
        if name.endswith('_bag'): return f.readline(4096).strip()==b'#ROSBAG V2.0'
        for line in f:
            line=line.strip()
            if not line or line.startswith(b'#'): continue
            try:
                vals=[float(s) for s in line.split()]
                return len(vals)==8 and all(math.isfinite(v) for v in vals)
            except ValueError: return False
    return False


def acquire(root, candidate):
    expected=json.loads(REGISTRY.read_text())
    root.mkdir(parents=True,exist_ok=True)
    for name,v in expected['files'].items():
        p=root/v['local']; tmp=p.with_suffix(p.suffix+'.partial')
        downloaded=not p.exists()
        try:
            if downloaded:
                with urlopen(v['uri'],timeout=180) as src,tmp.open('wb') as dst: copyfileobj(src,dst)
            local=tmp if downloaded else p
            sha,n=digest(local)
            if n<=0 or (v['sha256'] is not None and sha!=v['sha256']) or (v['bytes'] is not None and n!=v['bytes']):
                raise ValueError('unexpected bytes: '+name)
            if not first_record_ok(local,name): raise ValueError('unexpected source format: '+name)
            if downloaded: tmp.replace(p)
            v.update(sha256=sha,bytes=n)
        finally:
            tmp.unlink(missing_ok=True)
    expected['status']=CANDIDATE
    candidate.parent.mkdir(parents=True,exist_ok=True)
    with candidate.open('x') as f: f.write(json.dumps(expected,indent=2)+'\n')


def freeze(root,other_root,a,b,out,note):
    if root.resolve()==other_root.resolve() or a.resolve()==b.resolve(): raise ValueError('separate acquisitions required')
    if not isinstance(note,str) or not note.strip(): raise ValueError('explicit review note required')
    x,y=json.loads(a.read_text()),json.loads(b.read_text())
    if x.get('status')!=CANDIDATE or y.get('status')!=CANDIDATE or x!=y: raise ValueError('candidate manifests differ or are not first-acquisition records')
    check_files(root,x);check_files(other_root,y)
    x.update(status=FROZEN,review_note=note,candidate_manifest_sha256=[digest(a)[0],digest(b)[0]])
    out.parent.mkdir(parents=True,exist_ok=True)
    with out.open('x') as f: f.write(json.dumps(x,indent=2)+'\n')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=['acquire','freeze','verify'])
    p.add_argument('--root',type=Path,required=True)
    p.add_argument('--manifest',type=Path,required=True)
    p.add_argument('--other-root',type=Path)
    p.add_argument('--candidate-a',type=Path)
    p.add_argument('--candidate-b',type=Path)
    p.add_argument('--review-note')
    a=p.parse_args()
    if a.mode in ('acquire','freeze') and (a.manifest.resolve()==REGISTRY.resolve() or a.manifest.exists()): p.error('new output required; never overwrite frozen pins')
    if a.mode=='acquire':
        acquire(a.root,a.manifest)
        print('Candidate hashes only; independent acquisition and review required before replay.')
    elif a.mode=='freeze':
        if not all((a.other_root,a.candidate_a,a.candidate_b,a.review_note)): p.error('two acquisition roots/manifests and review note required')
        freeze(a.root,a.other_root,a.candidate_a,a.candidate_b,a.manifest,a.review_note)
        print('Matching bytes checked; human review note recorded, not independently authenticated.')
    else:
        verified_files(a.root,a.manifest)
        print('All source byte identities verified; not a scientific/physical validation.')


if __name__=='__main__': main()
