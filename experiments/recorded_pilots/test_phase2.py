import json
from pathlib import Path

import numpy as np
from atlas import distances
from PIL import Image
from transfer import plateau

ROOT=Path(__file__).resolve().parents[2]


def test_cross_site_parity():
    runs=json.loads(Path(__file__).with_name('transfer.json').read_text())['runs']
    assert len(runs)==6
    for run in runs:
        assert len(run['rows'])==8
        for row in run['rows']:
            assert len({v['cost'] for v in row.values()})==1
    cells={(x,y) for x in range(7) for y in range(6)}-{(3,y) for y in range(5)}
    landmarks=[distances(cells,(0,0))]
    result=plateau(cells,(0,1),(6,1),landmarks,list(map(np.asarray,runs[0]['model']['params'])))
    assert result['cost']==14


def test_recorded_fleet():
    import hashlib
    records=list(ROOT.glob('contributions/*/robot/rendered.json'))
    assert len(records)==26
    for record in records:
        r=json.loads(record.read_text())
        assert r['run']==49300308130
        assert hashlib.sha256(record.with_suffix('.png').read_bytes()).hexdigest()==r['frames'][-1]['sha256']
        with Image.open(record.with_suffix('.gif')) as gif:
            assert gif.n_frames==len(r['frames'])==5


def test_real_checkpoint_and_missions():
    import hashlib
    data=json.loads((ROOT/'robots/nine_run_49313398996.json').read_text())
    rows={r['id']:r for r in data['robots']}
    assert len(rows)==9 and all(r['valid'] and r['world_final_error_m']<.25 for r in rows.values())
    plan=rows['C01']['planner_details']
    assert plan['checkpoint_sha256']==hashlib.sha256(Path(__file__).with_name('atlas.json').read_bytes()).hexdigest()
    assert plan['score_lookups']>0 and rows['C02']['planner_details']['speed_updates']>0
