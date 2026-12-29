import json

import lilocbench_source_gate as gate
import pytest


@pytest.fixture
def sources(tmp_path,monkeypatch):
    a,b=tmp_path/'a',tmp_path/'b';a.mkdir();b.mkdir()
    for d in (a,b): (d/'s_gt.txt').write_text('# comment\n1 0 0 0 0 0 0 1\n')
    sha,n=gate.digest(a/'s_gt.txt')
    reg={'dataset':'fixture','source':'fixture','license':'fixture','citation':'fixture','files':{'s_gt':{'uri':'fixture','local':'s_gt.txt','role':'test','sha256':sha,'bytes':n}}}
    registry=tmp_path/'registry.json';registry.write_text(json.dumps(reg));monkeypatch.setattr(gate,'REGISTRY',registry)
    ca,cb=tmp_path/'a.json',tmp_path/'b.json';gate.acquire(a,ca);gate.acquire(b,cb)
    return a,b,ca,cb,tmp_path/'frozen.json'


def test_first_acquisition_not_verified(sources):
    a,b,ca,cb,f=sources
    with pytest.raises(ValueError): gate.verified_files(a,ca)


def test_freeze_matching_bytes(sources):
    a,b,ca,cb,f=sources
    gate.freeze(a,b,ca,cb,f,'software fixture review')
    assert gate.verified_files(b,f)['s_gt']==b/'s_gt.txt'
    with pytest.raises(FileExistsError): gate.freeze(a,b,ca,cb,f,'software fixture review')


def test_tampered_bytes_rejected(sources):
    a,b,ca,cb,f=sources
    (b/'s_gt.txt').write_text('2 0 0 0 0 0 0 1\n')
    with pytest.raises(ValueError): gate.freeze(a,b,ca,cb,f,'software fixture review')


def test_same_root_rejected(sources):
    a,b,ca,cb,f=sources
    with pytest.raises(ValueError): gate.freeze(a,a,ca,cb,f,'software fixture review')


def test_changed_metadata_rejected(sources):
    a,b,ca,cb,f=sources
    x=json.loads(cb.read_text());x['files']['s_gt']['uri']='different';cb.write_text(json.dumps(x))
    with pytest.raises(ValueError): gate.freeze(a,b,ca,cb,f,'software fixture review')
