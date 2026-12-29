"""Client-partitioned replay of artifact 16766205516. Never calls synthetic experience."""
import json
import sys
from pathlib import Path

import numpy as np
from plan_world import module

fed=module('contributions/16_federated_nav_learning/federated_nav.py','fed_train')


def samples(root,rid):
    wheel,imu=(np.loadtxt(root/f'{rid}_{name}.csv',delimiter=',',skiprows=1)
               for name in ['odometry','imu'])
    wheel=wheel[(wheel[:,0]>=imu[0,0])&(wheel[:,0]<=imu[-1,0])]
    yaw=np.interp(wheel[:,0],imu[:,0],np.unwrap(imu[:,1]))
    residual=np.unwrap(wheel[:,3])-yaw
    return [(np.array([np.sin(row[3]),np.cos(row[3]),row[4]]),np.array([target]))
            for row,target in zip(wheel,residual, strict=False)]


def train(root):
    cfg=fed.FedNavConfig(n_robots=4,input_dim=3,output_dim=1,local_epochs=1,global_rounds=10,lr=.002)
    model=fed.NavModel.random_init(3,1,seed=16)
    server=fed.FederatedServer(model,cfg)
    groups={rid:samples(root,rid) for rid in ['C01','C03','C04','C06']}
    held=samples(root,'C02')
    def mse(data):
        return float(np.mean([(model.predict(x)-y)**2 for x,y in data]))
    initial=mse(held)
    curve=[]
    for _ in range(cfg.global_rounds):
        updates=[]
        for i,data in enumerate(groups.values()):
            client=fed.FederatedRobotClient(i,model,cfg)
            client._experience=data
            updates.append((client.local_train(),len(data)))
        model.set_params(server.aggregate(updates))
        curve.append({k:mse(v) for k,v in groups.items()})
    return dict(artifact=16766205516,seed=16,train_mse=curve,holdout='C02',
                initial_mse=initial,holdout_mse=mse(held),
                zero_mse=float(np.mean([y**2 for x,y in held])),
                W=model.W.tolist(),b=model.b.tolist())


if __name__=='__main__':
    Path(__file__).with_name('fed.json').write_text(json.dumps(train(Path(sys.argv[1])),indent=2)+'\n')
