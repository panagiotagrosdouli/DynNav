"""Triangulate one measured depth image in its optical frame."""
import sys
from pathlib import Path

import numpy as np
from perception import frames


def mesh(root):
    image=frames(root,'C23',['depth'])[1]['depth']
    depth=np.frombuffer(bytes(image.data),dtype='<f4').reshape(120,160)[::3,::3]
    f=80/np.tan(1.047/2)
    v,u=np.nonzero((depth>.1)&(depth<5))
    z=depth[v,u]
    points=np.c_[(3*u-79.5)*z/f,(3*v-59.5)*z/f,z]
    ids=dict(zip(zip(v,u, strict=False),range(len(points)), strict=False))
    faces=[]
    for (i,j),a in ids.items():
        b,c,d=(ids.get(q) for q in [(i+1,j),(i,j+1),(i+1,j+1)])
        for tri in [(a,b,c),(b,d,c)]:
            if None not in tri and np.ptp(z[list(tri)])<.15:
                faces.append(tri)
    if not faces:
        raise ValueError('no contiguous depth triangles')
    with Path('robots/rgbd/observed.obj').open('w') as stream:
        stream.write(f'# C23 optical frame {image.header.stamp.sec}.{image.header.stamp.nanosec:09d} s\n')
        np.savetxt(stream,points,fmt='v %.6f %.6f %.6f')
        np.savetxt(stream,np.asarray(faces)+1,fmt='f %d %d %d')
    print(len(points),len(faces))

if __name__=='__main__':
    mesh(Path(sys.argv[1]))
