"""Conservative controller adaptation of a validated four-connected grid path.

No new goal, planner substitution, or free-space assumption is introduced.
Only cells in the original path's one-cell corridor can be used.
"""
from __future__ import annotations

import math


def intersected_cells(a, b):
    """Closed unit cells intersecting the segment between integer cell centers."""
    dx,dy=b[0]-a[0],b[1]-a[1]
    for x in range(min(a[0],b[0]),max(a[0],b[0])+1):
        for y in range(min(a[1],b[1]),max(a[1],b[1])+1):
            lo,hi=0.,1.
            for origin,delta,center in ((a[0],dx,x),(a[1],dy,y)):
                if delta==0:
                    if abs(origin-center)>.5:
                        lo,hi=1.,0.
                else:
                    t1=(center-.5-origin)/delta
                    t2=(center+.5-origin)/delta
                    lo=max(lo,min(t1,t2))
                    hi=min(hi,max(t1,t2))
            if lo<=hi+1e-12:
                yield x,y


def adapt(route, grid):
    route=[tuple(p) for p in route]
    if len(route)<2 or any(not grid.free(c) for c in route) or any(
            abs(a[0]-b[0])+abs(a[1]-b[1])!=1 for a,b in zip(route,route[1:], strict=False)):
        raise ValueError("invalid native four-connected route")
    corridor={(x+dx,y+dy) for x,y in route for dx,dy in ((0,0),(1,0),(-1,0),(0,1),(0,-1))}
    anchors=[route[0]]
    i=0
    while i<len(route)-1:
        for j in range(len(route)-1,i,-1):
            cells=list(intersected_cells(route[i],route[j]))
            if all(c in corridor and grid.free(c) for c in cells):
                anchors.append(route[j])
                i=j
                break
        else:
            raise RuntimeError("no conservative controller segment")
    points=[tuple(float(v) for v in grid.point(anchors[0]))]
    for a,b in zip(anchors,anchors[1:], strict=False):
        p,q=grid.point(a),grid.point(b)
        n=max(1,math.ceil(math.dist(p,q)/grid.res))
        for k in range(1,n+1):
            points.append(tuple(float(u+(v-u)*k/n) for u,v in zip(p,q, strict=False)) if k<n else tuple(float(v) for v in q))
    return points,anchors
