"""Frozen CLIP and telemetry probe for simulated marker visibility, not failure causation."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import torch
from perception import ROOT, frames
from PIL import Image
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss
from transformers import CLIPModel, CLIPProcessor


def data(root,rid):
    rec=json.loads(next((ROOT/'contributions').glob(rid[1:]+'_*/robot/rendered.json')).read_text())
    odom=np.loadtxt(root/str(rec['artifact'])/f'{rid}_odometry.csv',delimiter=',',skiprows=1)
    result=[]
    for row in frames(root,rid,['rgb']):
        msg=row['rgb']
        t=msg.header.stamp.sec+msg.header.stamp.nanosec/1e9
        if not odom[0,0]<=t<=odom[-1,0]:
            continue
        a=np.frombuffer(bytes(msg.data),dtype=np.uint8).reshape(120,160,3)
        mask=(a[:,:,0]>a[:,:,2]*1.3)&(a[:,:,0]>50)
        speed,yaw=(np.interp(t,odom[:,0],odom[:,i]) for i in [4,3])
        result.append((Image.fromarray(a),t,speed,yaw,int(mask.sum()>60)))
    return result


if __name__=='__main__':
    root,folder=map(Path,sys.argv[1:])
    torch.set_num_threads(2)
    model=CLIPModel.from_pretrained(folder,local_files_only=True,weights_only=True).eval()
    processor=CLIPProcessor.from_pretrained(folder,local_files_only=True)
    prompts=['a plain empty gray scene','an orange box on a gray floor']
    inputs=processor(text=prompts,return_tensors='pt',padding=True)
    with torch.no_grad():
        text=model.get_text_features(**inputs)
        text=text/text.norm(dim=1,keepdim=True)
    groups={}
    for rid in ['C07','C10','C14','C17','C11','C20']:
        rows=data(root,rid)
        images=processor(images=[r[0] for r in rows],return_tensors='pt')['pixel_values']
        with torch.no_grad():
            vec=torch.cat([model.get_image_features(batch) for batch in images.split(4)])
            vec=vec/vec.norm(dim=1,keepdim=True)
            logits=(vec@text.T)*model.logit_scale.exp()
        z=np.array([r[1:] for r in rows])
        groups[rid]=(np.c_[(logits[:,1]-logits[:,0]).numpy(),z[:,1:3]],z[:,3],z[:,0])
    x,y,_=(np.concatenate(v) for v in zip(*list(groups.values())[:4], strict=False))
    model=LogisticRegression(C=1.,max_iter=1000).fit(x,y)
    out=dict(model='openai/clip-vit-base-patch32',weights_sha256=hashlib.sha256((folder/'pytorch_model.bin').read_bytes()).hexdigest(),
             prompts=prompts,train=['C07','C10','C14','C17'],n_train=len(y),coef=model.coef_.tolist(),
             intercept=model.intercept_.tolist(),test={})
    for rid in ['C11','C20']:
        features,target,times=groups[rid]
        p=model.predict_proba(features)[:,1]
        accepted=np.maximum(p,1-p)>=.8
        out['test'][rid]=dict(times=times.tolist(),features=features.tolist(),scores=p.tolist(),
            proxy=target.tolist(),accuracy=float(np.mean((p>=.5)==target)),
            clip_only_accuracy=float(np.mean((features[:,0]>=0)==target)),
            brier=brier_score_loss(target,p),accepted=int(accepted.sum()),
            correct_accepted=int(sum(accepted&((p>=.5)==target))))
    Path(__file__).with_name('visual_probe.json').write_text(json.dumps(out,indent=2)+'\n')
