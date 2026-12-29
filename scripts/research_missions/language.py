"""Frozen Qwen encoder with a fitted closed-vocabulary mission head."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import torch
from sklearn.linear_model import LogisticRegression
from transformers import AutoModel, AutoTokenizer

if __name__=='__main__':
    folder=Path(sys.argv[1])
    torch.set_num_threads(2)
    tokenizer=AutoTokenizer.from_pretrained(folder,local_files_only=True)
    model=AutoModel.from_pretrained(folder,torch_dtype=torch.float32,local_files_only=True).eval()
    zones=['dock','office']
    train=[f'{action} the {zone}.' for action in ['Go to','Visit','Navigate to','Reach','Proceed to','Drive to'] for zone in zones]
    test=['Please travel to the dock.','Please travel to the office.','Head for the docking station.','Head for the office building.']
    batch=tokenizer(train+test,padding=True,return_tensors='pt')
    with torch.inference_mode():
        hidden=model(**batch,use_cache=False).last_hidden_state
        x=hidden[torch.arange(len(hidden)),batch.attention_mask.sum(1)-1].numpy()
    x=x/np.linalg.norm(x,axis=1,keepdims=True)
    head=LogisticRegression(C=100,max_iter=1000).fit(x[:len(train)],zones*6)
    result=[]
    for instruction,p in zip(test,head.predict_proba(x[len(train):]), strict=False):
        label=head.classes_[p.argmax()]
        result.append(dict(instruction=instruction,confidence=float(p.max()),
                           waypoints=[dict(label=label,action='navigate',priority=1)]))
    with (folder/'model.safetensors').open('rb') as f:
        sha=hashlib.file_digest(f,'sha256').hexdigest()
    out=dict(model='Qwen/Qwen2.5-0.5B-Instruct',sha256=sha,train=train,labels=zones*6,
             coef=head.coef_.tolist(),intercept=head.intercept_.tolist(),test=result)
    Path(__file__).with_name('language.json').write_text(json.dumps(out,indent=2)+'\n')
