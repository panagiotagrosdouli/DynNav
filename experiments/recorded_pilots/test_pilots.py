import json
from pathlib import Path
import pytest
import numpy as np
from atlas import search, distances, features
from clarity import parse


def test_detour():
    cells = {(x,y) for x in range(5) for y in range(4)}-{(2,y) for y in range(3)}
    model = [[[1]*5],[0],[1000],0]
    for name in ('dijkstra','astar','alt','learned'):
        path,stats = search(cells,(0,0),(4,0),name,[distances(cells,(1,1))],model)
        assert len(path)==11 and set(path)<=cells
        assert (stats['neural_calls']>0)==(name=='learned')
    with pytest.raises(ValueError):
        search(cells,(0,0),(2,0),'astar')


def test_malformed():
    with pytest.raises(ValueError):
        parse('ok\n1 2 3 4 5 6\n')


def test_artifacts():
    for name in ('atlas','clarity'):
        runs = json.loads(Path(__file__).with_name(name+'.json').read_text())['runs']
        assert len(runs)==(3 if name=='atlas' else 15)
        for run in runs:
            if name=='atlas':
                assert len(set(map(tuple,run['points'])))==60
                assert len(run['pairs'])==12
                for row in run['pairs']:
                    assert len({r['cost'] for r in row.values()})==1
                    assert row['learned']['neural_calls']>0
            else:
                assert run['max_margin_error'] < 1e-10
                assert run['correct']==sum(a==b for a,b in zip(run['pred'],run['truth']))
                assert run['accepted']==sum(p>=.8 for p in run['confidence'])
