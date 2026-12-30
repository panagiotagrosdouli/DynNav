import importlib.util
from pathlib import Path

import numpy as np
from replay import align


def test_z_buffer():
    z=np.full((2,20),np.inf)
    z[1,2]=1.
    z[1,3]=1.1
    z[0,18]=.3
    aligned=align(z,100.)
    assert np.count_nonzero(aligned)==1
    assert aligned[1,13]==1.


def test_export_orientation(tmp_path):
    from types import SimpleNamespace as Record
    path=Path('ros2_ws/src/dynnav_bringup/scripts/occupancy_export.py')
    spec=importlib.util.spec_from_file_location('exporter',path)
    exporter=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(exporter)
    origin=Record(position=Record(x=-1.,y=0.,z=0.),orientation=Record(x=0.,y=0.,z=0.,w=1.))
    grid=Record(header=Record(frame_id='map'),info=Record(width=2,height=2,resolution=.05,origin=origin),data=[0,100,-1,50])
    exporter.save(grid,tmp_path)
    assert (tmp_path/'map.pgm').read_bytes().endswith(bytes([205,205,254,0]))
