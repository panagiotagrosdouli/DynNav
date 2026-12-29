"""Fit C13's deterministic tanh state transition to wheel telemetry and commands."""
import json
import sys
from pathlib import Path

import numpy as np
import torch

torch.set_num_threads(1)
torch.manual_seed(13)


def sequence(root,rid):
    # Prefer the rendered batch, never an unrelated commissioning recording.
    record=json.loads(next(Path('contributions').glob(rid[1:]+'_*/robot/rendered.json')).read_text())
    folder=root/str(record['artifact'])
    cmd=np.loadtxt(folder/f'{rid}_commands.csv',delimiter=',',usecols=(0,1,2),skiprows=1)
    odom=np.loadtxt(folder/f'{rid}_odometry.csv',delimiter=',',skiprows=1)
    t=cmd[:,0]+odom[0,0]
    speed=np.interp(t,odom[:,0],odom[:,4])
    return torch.tensor(np.c_[speed[:-1],cmd[:-1,1:],speed[1:]],dtype=torch.float32)


def rollout(seq,W,D):
    h=torch.zeros(8)
    predictions=[]
    for row in seq:
        h=torch.tanh(torch.cat([h,row[:3]])@W)
        predictions.append(h@D)
    return torch.stack(predictions)


if __name__=='__main__':
    root=Path(sys.argv[1])
    train=[sequence(root,i) for i in ['C01','C03','C04','C06']]
    test=sequence(root,'C13')
    W=torch.nn.Parameter(torch.randn(11,8)*.1)
    D=torch.nn.Parameter(torch.randn(8)*.1)
    opt=torch.optim.Adam([W,D],lr=.01)
    losses=[]
    for _ in range(120):
        loss=torch.stack([(rollout(x,W,D)-x[:,3]).square().mean() for x in train]).mean()
        opt.zero_grad()
        loss.backward()
        opt.step()
        losses.append(loss.item())
    out=dict(seed=13,loss=losses,W=W.detach().tolist(),D=D.detach().tolist(),
             holdout_mse=(rollout(test,W,D)-test[:,3]).square().mean().item(),
             persistence_mse=(test[:,0]-test[:,3]).square().mean().item())
    Path(__file__).with_name('transition.json').write_text(json.dumps(out,indent=2)+'\n')
