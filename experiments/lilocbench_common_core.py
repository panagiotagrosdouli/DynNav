"""Offline shared-data contracts; no actuation or certified safety guarantee."""
import math

import numpy as np
from scipy.ndimage import distance_transform_edt


def relative_xy(a, b):
    """Planar displacement expressed in the initial body frame; rows x,y,yaw."""
    dx, dy = b[:2] - a[:2]
    c, s = math.cos(a[2]), math.sin(a[2])
    return np.array([c*dx+s*dy, -s*dx+c*dy])


def windows(odom, gt, horizon=1., tolerance=.1):
    """Rows t,x,y,yaw. Prior-only features, future odom/GT for labels only."""
    odom, gt = np.asarray(odom, float), np.asarray(gt, float)
    for a in (odom, gt):
        if a.ndim != 2 or a.shape[1] != 4 or len(a)<3 or not np.isfinite(a).all() or np.any(np.diff(a[:,0])<=0):
            raise ValueError('invalid pose stream')
    if not math.isfinite(horizon) or horizon<=0 or not 0<tolerance<=.1:
        raise ValueError('invalid time contract')
    def lookup(a,t,causal):
        k=int(np.searchsorted(a[:,0],t,side='right'))
        ids=[i for i in ((k-1,) if causal else (k-1,k)) if 0<=i<len(a)]
        if not ids: return None
        i=min(ids,key=lambda i:(abs(a[i,0]-t),i))
        return a[i] if abs(a[i,0]-t)<=tolerance else None
    rows=[]; attempted=0
    start=math.ceil(max(odom[0,0],gt[0,0])+horizon)
    stop=min(odom[-1,0],gt[-1,0])-horizon
    for t in np.arange(start,stop+1e-9,2*horizon):
        attempted+=1
        p,a,b=(lookup(odom,t-horizon,True),lookup(odom,t,True),lookup(odom,t+horizon,False))
        g,h=(lookup(gt,t,False),lookup(gt,t+horizon,False))
        if any(v is None for v in (p,a,b,g,h)): continue
        dt=a[0]-p[0]
        if dt<=0 or b[0]<=a[0] or h[0]<=g[0]: continue
        if max(abs(a[0]-g[0]),abs(b[0]-h[0]))>tolerance: continue
        xy=relative_xy(p[1:],a[1:])/dt
        yaw=math.atan2(math.sin(a[3]-p[3]),math.cos(a[3]-p[3]))/dt
        error=np.linalg.norm(relative_xy(a[1:],b[1:])-relative_xy(g[1:],h[1:]))
        rows.append([t,*np.abs(xy),abs(yaw),error,g[1],g[2]])
    return np.asarray(rows,float).reshape(-1,7), attempted


def upper_quantile(scores, level=.95):
    a=np.asarray(scores,float)
    if a.ndim!=1 or not np.isfinite(a).all() or not 0<level<1:
        raise ValueError('invalid calibration scores')
    k=math.ceil((len(a)+1)*level)
    if not 1<=k<=len(a): raise ValueError('insufficient calibration rows')
    return float(np.sort(a)[k-1])


def conservative_mask(free, resolution, radius):
    """Center-to-cell-square lower bound, including outside-map unknown."""
    f=np.asarray(free)
    if f.ndim!=2 or not f.size or f.dtype.kind!='b' or not math.isfinite(resolution) or resolution<=0 or not math.isfinite(radius) or radius<0:
        raise ValueError('invalid geometry')
    if radius==0: return f.copy()
    d=distance_transform_edt(np.pad(f,1,constant_values=False))[1:-1,1:-1]*resolution
    return f & (d-resolution/math.sqrt(2)>radius)


def spatial_cvar(values, level=.9):
    a=np.asarray(values,float)
    if a.ndim!=1 or not len(a) or not np.isfinite(a).all() or np.any((a<0)|(a>1)) or not 0<=level<1:
        raise ValueError('invalid spatial scores')
    a=np.sort(a)[::-1]; m=(1-level)*len(a); k=int(m)
    return float((a[:k].sum()+(m-k)*(a[k] if k<len(a) else 0))/m)


def coverage(errors, radii):
    e,r=np.asarray(errors,float),np.asarray(radii,float)
    if e.ndim!=1 or e.shape!=r.shape or not len(e) or not np.isfinite(e).all() or not np.isfinite(r).all() or np.any(e<0) or np.any(r<0):
        raise ValueError('invalid coverage inputs')
    return {'n':len(e),'covered':int(np.sum(e<=r)),'coverage':float(np.mean(e<=r)), 'mean_radius_m':float(r.mean())}
