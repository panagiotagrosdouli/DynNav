"""Frozen pinhole geometry and adjacent-frame RGB-D visual odometry baseline."""
import math

import numpy as np

K=np.array([[525.,0.,319.5],[0.,525.,239.5],[0.,0.,1.]],dtype=np.float64)
DEPTH_SCALE=5000.  # original TUM PNG units per metre; zero means unavailable.


def backproject(u,v,depth):
    u,v,z=np.broadcast_arrays(np.asarray(u,dtype=float),np.asarray(v,dtype=float),np.asarray(depth,dtype=float))
    return np.stack(((u-K[0,2])*z/K[0,0],(v-K[1,2])*z/K[1,1],z),axis=-1)


def cloud(depth):
    if depth.shape!=(480,640) or depth.dtype!=np.dtype("uint16"):
        raise ValueError("expected original 16-bit registered depth")
    u,v=np.meshgrid(np.arange(0,640,8),np.arange(0,480,8))
    z=depth[v,u].astype(np.float64)/DEPTH_SCALE
    mask=(z>=.15)&(z<=5.)
    return np.ascontiguousarray(backproject(u[mask],v[mask],z[mask]),dtype="<f4")


def estimate(previous_rgb,previous_depth,current_rgb):
    import cv2
    orb=cv2.ORB_create(nfeatures=1500)
    a,da=orb.detectAndCompute(cv2.cvtColor(previous_rgb,cv2.COLOR_RGB2GRAY),None)
    b,db=orb.detectAndCompute(cv2.cvtColor(current_rgb,cv2.COLOR_RGB2GRAY),None)
    if da is None or db is None or len(db)<2:
        return dict(ok=False,reason="no descriptors")
    matches=cv2.BFMatcher(cv2.NORM_HAMMING).knnMatch(da,db,k=2)
    object_points=[];image_points=[];used=set()
    for pair in matches:
        if len(pair)!=2 or pair[0].distance>=.75*pair[1].distance:
            continue
        m=pair[0]
        if m.trainIdx in used:
            continue
        u,v=a[m.queryIdx].pt;ix,iy=round(u),round(v)
        if not (0<=ix<640 and 0<=iy<480):
            continue
        z=float(previous_depth[iy,ix])/DEPTH_SCALE
        if not .15<=z<=5.:
            continue
        used.add(m.trainIdx)
        object_points.append(backproject(u,v,z))
        image_points.append(b[m.trainIdx].pt)
    n=len(object_points)
    if n<12:
        return dict(ok=False,reason="insufficient depth-supported matches",matches=n)
    obj=np.asarray(object_points,dtype=np.float64)
    img=np.asarray(image_points,dtype=np.float64)
    cv2.setRNGSeed(2026)
    ok,rvec,tvec,inliers=cv2.solvePnPRansac(obj,img,K,None,iterationsCount=200,
        reprojectionError=3.,confidence=.99,flags=cv2.SOLVEPNP_EPNP)
    if not ok or inliers is None or len(inliers)<10:
        return dict(ok=False,reason="PnP inlier gate failed",matches=n,inliers=0 if inliers is None else len(inliers))
    ix=inliers.ravel()
    rot,_=cv2.Rodrigues(rvec);t=tvec.reshape(3)
    proj,_=cv2.projectPoints(obj[ix],rvec,tvec,K,None)
    err=np.linalg.norm(proj.reshape(-1,2)-img[ix],axis=1)
    if not np.isfinite(rot).all() or not np.isfinite(t).all() or np.any((obj[ix]@rot.T+t)[:,2]<=0):
        return dict(ok=False,reason="nonfinite or behind-camera solution",matches=n,inliers=len(ix))
    return dict(ok=True,matches=n,inliers=len(ix),reprojection_rmse_px=float(np.sqrt(np.mean(err**2))),
                current_from_previous_R=rot.tolist(),current_from_previous_t_m=t.tolist())


def relative_error(estimate_row,previous_gt,current_gt):
    from scipy.spatial.transform import Rotation
    p,q=np.asarray(previous_gt),np.asarray(current_gt)
    if p.shape!=(7,) or q.shape!=(7,) or not np.isfinite([p,q]).all():
        raise ValueError("invalid reference poses")
    rp,rq=Rotation.from_quat(p[3:]).as_matrix(),Rotation.from_quat(q[3:]).as_matrix()
    rgt=rq.T@rp;tgt=rq.T@(p[:3]-q[:3])
    re=np.asarray(estimate_row["current_from_previous_R"])
    te=np.asarray(estimate_row["current_from_previous_t_m"])
    # Relative transforms map previous optical coordinates to current coordinates.
    return dict(translation_error_m=float(np.linalg.norm(te-tgt)),
                rotation_error_deg=math.degrees(Rotation.from_matrix(rgt.T@re).magnitude()))
