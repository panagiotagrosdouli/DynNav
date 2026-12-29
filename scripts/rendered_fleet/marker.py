"""Frozen CLIP image/text inference and training-split logistic fusion."""
import hashlib
import json
from pathlib import Path

import numpy as np


class Marker:
    def __init__(self,folder):
        import torch
        from transformers import CLIPModel, CLIPProcessor
        self.torch=torch
        torch.set_num_threads(2)
        self.spec=json.loads(Path(__file__).with_name('visual_probe.json').read_text())
        with (folder/'pytorch_model.bin').open('rb') as f:
            if hashlib.file_digest(f,'sha256').hexdigest()!=self.spec['weights_sha256']:
                raise ValueError('CLIP weight digest mismatch')
        self.model=CLIPModel.from_pretrained(folder,local_files_only=True,weights_only=True).eval()
        self.processor=CLIPProcessor.from_pretrained(folder,local_files_only=True)
        inputs=self.processor(text=self.spec['prompts'],return_tensors='pt',padding=True)
        with torch.no_grad():
            text=self.model.get_text_features(**inputs)
            self.text=text/text.norm(dim=1,keepdim=True)

    def estimate(self,msg,speed,yaw):
        from PIL import Image
        if msg.encoding!='rgb8':
            raise ValueError('RGB input required')
        image=Image.frombytes('RGB',(msg.width,msg.height),bytes(msg.data))
        with self.torch.no_grad():
            values=self.processor(images=image,return_tensors='pt')['pixel_values']
            vec=self.model.get_image_features(values)
            logits=(vec/vec.norm(dim=1,keepdim=True)@self.text.T)*self.model.logit_scale.exp()
            contrast=float(logits[0,1]-logits[0,0])
        contributions=np.array(self.spec['coef'][0])*[contrast,speed,yaw]
        prob=float(1/(1+np.exp(-contributions.sum()-self.spec['intercept'][0])))
        return dict(probability=prob,contrast=contrast,terms=contributions.tolist(),
                    assessment='marker visible' if prob>=.8 else 'marker absent' if prob<=.2 else 'abstain',
                    speed=speed,yaw=yaw,cause=None)
