"""Planar scan registration and pose graph from C25 recorded simulator messages."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from mcap_ros2.reader import read_ros2_messages
from scipy.optimize import least_squares
from scipy.spatial import cKDTree


def rot(a):
    c,s=np.cos(a),np.sin(a)
    return np.array([[c,-s],[s,c]])


def relative(a,b):
    return np.r_[rot(-a[2])@(b[:2]-a[:2]),b[2]-a[2]]


def register(reference,moving,initial):
    tree=cKDTree(reference)
    pose=initial.copy()
    for _ in range(10):
        aligned=moving@rot(pose[2]).T+pose[:2]
        dist,index=tree.query(aligned)
        keep=dist<.16
        if keep.sum()<5 or len(set(index[keep]))<4:
            return None
        a,b=moving[keep],reference[index[keep]]
        u,_,vh=np.linalg.svd((a-a.mean(0)).T@(b-b.mean(0)))
        R=vh.T@np.diag([1,np.linalg.det(vh.T@u.T)])@u.T
        pose=np.r_[b.mean(0)-R@a.mean(0),np.arctan2(R[1,0],R[0,0])]
    if np.linalg.norm(pose-initial)>.2:
        return None
    return pose


def main(root):
    bag=root/'bag/bag_0.mcap'
    expected=json.loads(next(Path('contributions').glob('25_*/robot/rendered.json')).read_text())
    if hashlib.sha256(bag.read_bytes()).hexdigest()!=expected['mcap_sha256']:
        raise ValueError('MCAP checksum mismatch')
    wheel,truth=(np.loadtxt(root/f'C25_{key}.csv',delimiter=',',skiprows=1)
                 for key in ('odometry','ground_truth'))
    scans=[]
    for msg in read_ros2_messages(str(bag),topics=['/model/c25/scan']):
        m=msg.ros_msg
        t=m.header.stamp.sec+m.header.stamp.nanosec*1e-9
        if not max(wheel[0,0],truth[0,0])<=t<=min(wheel[-1,0],truth[-1,0]):
            continue
        r=np.array(m.ranges)
        a=m.angle_min+np.arange(len(r))*m.angle_increment
        valid=np.isfinite(r)&(r>m.range_min)&(r<m.range_max)
        scans.append((t,np.c_[r[valid]*np.cos(a[valid])+.05,r[valid]*np.sin(a[valid])]))
    times=[t for t,_ in scans]
    def trajectory(rows):
        return np.stack([np.interp(times,rows[:,0],rows[:,i]) for i in [1,2,3]],axis=1)
    prior=trajectory(wheel)
    edges=[]
    for j in range(1,len(scans)):
        for gap in (1,3,5):
            i=j-gap
            if i<0:
                continue
            delta=relative(prior[i],prior[j])
            if gap==1:
                edges.append((i,j,delta,.025))
            match=register(scans[i][1],scans[j][1],delta)
            if match is not None:
                edges.append((i,j,match,.05))
    if len(edges)<len(scans):
        raise RuntimeError('No scan constraints')
    def poses(x):
        return np.vstack([prior[0],x.reshape(-1,3)])
    def errors(x):
        p=poses(x)
        return np.concatenate([(relative(p[i],p[j])-d)/scale for i,j,d,scale in edges])
    solution=least_squares(errors,prior[1:].ravel(),loss='soft_l1',max_nfev=40)
    if not solution.success:
        raise RuntimeError(solution.message)
    fitted=poses(solution.x)
    reference=trajectory(truth)
    def rmse(p):
        return float(np.mean(np.sum((p[:,:2]-reference[:,:2])**2,axis=1))**.5)
    points=np.concatenate([q@rot(p[2]).T+p[:2] for (_,q),p in zip(scans,fitted, strict=False)])
    out=Path('robots/lidar')
    out.mkdir(exist_ok=True)
    np.savetxt(out/'trajectory.csv',np.c_[times,prior,fitted,reference],delimiter=',',fmt='%.8f',
               header='t,odom_x,odom_y,odom_yaw,fit_x,fit_y,fit_yaw,gt_x,gt_y,gt_yaw',comments='')
    with (out/'map.pcd').open('w') as f:
        f.write(f'VERSION .7\nFIELDS x y z\nSIZE 4 4 4\nTYPE F F F\nCOUNT 1 1 1\nWIDTH {len(points)}\nHEIGHT 1\nVIEWPOINT 0 0 0 1 0 0 0\nPOINTS {len(points)}\nDATA ascii\n')
        np.savetxt(f,np.c_[points,np.zeros(len(points))],fmt='%.7f')
    report=dict(artifact=16760042933,scans=len(scans),points=len(points),icp_edges=len(edges)-len(scans)+1,
                odometry_rmse_m=rmse(prior),graph_rmse_m=rmse(fitted))
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report)


if __name__=='__main__':
    main(Path(sys.argv[1]))
