"""Train on Dataset1 only; frozen evaluation on real sessions 2/3."""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import torch
from eval_mrclam_neural_pilot import windows
from torch import nn

root,out=map(Path,sys.argv[1:])
R=Path(__file__).resolve().parent.parent/'results'
m=json.loads((R/'mrclam_three_way_uncertainty.json').read_text())
p=json.loads((R/'c02_external_session_protocol_2026-12-13.json').read_text())
torch.set_num_threads(1)
torch.use_deterministic_algorithms(True)
def data(session,robot,h):
    paths=[x['path'] for x in m['source_files'][2*(robot-1):2*robot]] if session==1 else [x['paths'][0] for x in p['sources'] if x['session']==session and x['robot']==robot]
    return windows(*[np.loadtxt(root/x) for x in paths],h)
def q(x):
    return float(np.sort(x)[min(len(x)-1,int(np.ceil((len(x)+1)*.95))-1)])
results=[]
for h in (1,3):
    train=np.concatenate([data(1,r,h) for r in (1,2,3)])
    cal=np.concatenate([data(1,r,h) for r in (4,5)])
    mu=train[:,:2].mean(0); sd=np.maximum(train[:,:2].std(0),1e-6)
    ys=max(train[:,2].std(),1e-6)
    def x(a): return torch.tensor((a[:,:2]-mu)/sd,dtype=torch.float32)
    def fit(seed,drop):
        torch.manual_seed(seed)
        model=nn.Sequential(nn.Linear(2,64),nn.ReLU(),nn.Dropout(drop),nn.Linear(64,64),nn.ReLU(),nn.Dropout(drop),nn.Linear(64,1))
        opt=torch.optim.Adam(model.parameters(),lr=.001)
        xx=x(train); yy=torch.tensor(train[:,2]/ys,dtype=torch.float32)
        for _epoch in range(60):
            for ix in torch.randperm(len(train)).split(128):
                z=model(xx[ix]).flatten().clamp(-7,5)
                loss=(2*z+.5*yy[ix].square()*torch.exp(-2*z)).mean()
                assert torch.isfinite(loss)
                opt.zero_grad();loss.backward();opt.step()
        model.eval()
        return model
    models=[fit(20261224+h+i*100,0.) for i in range(5)]
    dropout=fit(20261224+h,.1)
    def scales(a):
        with torch.no_grad():
            pred=torch.stack([m(x(a)).flatten().clamp(-7,5).exp() for m in models])
            torch.manual_seed(20261224+h+999)
            dropout.train()
            mc=torch.stack([dropout(x(a)).flatten().clamp(-7,5).exp() for _ in range(32)])
            dropout.eval()
            return {'heteroscedastic':pred[0].numpy()*ys,'deep_ensemble':pred.square().mean(0).sqrt().numpy()*ys,'mc_dropout':mc.square().mean(0).sqrt().numpy()*ys}
    qc={k:q(cal[:,2]/v) for k,v in scales(cal).items()}
    groups=[data(1,r,h) for r in (4,5)]
    gq={k:max(q(g[:,2]/scales(g)[k]) for g in groups) for k in qc}
    fixed=q(cal[:,2])
    layers=[m for m in models[0] if isinstance(m,nn.Linear)]
    def arr(name,a):
        return 'static const double '+name+'[]={'+','.join(format(float(v),'.17g') for v in np.asarray(a).flatten())+'};\n'
    header=arr('mu',mu)+arr('sd',sd)+arr('scale',[ys*gq['heteroscedastic']])
    for i,l in enumerate(layers):
        header+=arr('w'+str(i),l.weight.detach().numpy())+arr('b'+str(i),l.bias.detach().numpy())
    src=out.parent/f'native_h{h}.cpp'
    src.write_text('#include <cmath>\n#include <algorithm>\n#include <iostream>\n#include <iomanip>\n#include <chrono>\n'+header+'''
double radius(double v,double w){
 double x[2]={(std::abs(v)-mu[0])/sd[0],(std::abs(w)-mu[1])/sd[1]},a[64],b[64];
 for(int i=0;i<64;i++){double z=b0[i];for(int j=0;j<2;j++)z+=w0[i*2+j]*x[j];a[i]=std::max(0.,z);}
 for(int i=0;i<64;i++){double z=b1[i];for(int j=0;j<64;j++)z+=w1[i*64+j]*a[j];b[i]=std::max(0.,z);}
 double z=b2[0];for(int j=0;j<64;j++)z+=w2[j]*b[j];
 return scale[0]*std::exp(std::clamp(z,-7.,5.));
}
int main(){double v,w;while(std::cin>>v>>w){auto t=std::chrono::steady_clock::now();double r=radius(v,w);auto n=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-t).count();std::cout<<std::setprecision(17)<<r<<" "<<n<<"\\n";}}
''')
    # Retain exact exported coefficients and metadata for downstream integration.
    meta=dict(horizon=h,feature_order=['abs_linear_velocity','abs_angular_velocity'],mean=mu.tolist(),std=sd.tolist(),target_scale=float(ys),conformal_quantile=float(gq['heteroscedastic']),layers=[dict(weight=l.weight.detach().numpy().tolist(),bias=l.bias.detach().numpy().tolist()) for l in layers])
    (out.parent/f'native_h{h}.json').write_text(json.dumps(meta,allow_nan=False))
    exe=src.with_suffix('')
    subprocess.run(['g++','-O3','-std=c++17',str(src),'-o',str(exe)],check=True)

    for session in (2,3):
        for robot in range(1,6):
            a=data(session,robot,h); err=a[:,2]
            ref=gq['heteroscedastic']*scales(a)['heteroscedastic']
            native=np.loadtxt(subprocess.run([str(exe)],input=''.join(f'{v:.17g} {w:.17g}\n' for v,w in a[:,:2]),text=True,capture_output=True,check=True).stdout.splitlines())
            assert np.allclose(native[:,0],ref,rtol=2e-5,atol=1e-7)
            assert np.array_equal(err<=ref,err<=native[:,0])
            print(json.dumps(dict(kind='native',session=session,robot=robot,h=h,n=len(a),max_abs_error=float(np.max(np.abs(native[:,0]-ref))),decision_disagreements=int(np.sum((err<=ref)!=(err<=native[:,0]))),median_ns=float(np.median(native[:,1])),p95_ns=float(np.quantile(native[:,1],.95)))))
            for method,b in [('fixed',np.full(len(a),fixed))]+[(k,qc[k]*v) for k,v in scales(a).items()]+[(k+'_max_group',gq[k]*v) for k,v in scales(a).items()]:
                assert np.isfinite(b).all()
                miss=err>b
                local=1-np.convolve(miss.astype(float),np.ones(60)/60,mode='valid')
                row=dict(min_local_coverage=float(local.min()),local_below_90=float(np.mean(local<.9-1e-12)),session=session,robot=robot,h=h,method=method,n=len(a),coverage=float(np.mean(err<=b)),radius=float(b.mean()))
                results.append(row);print(json.dumps(row))
out.write_text(json.dumps(results,indent=2,allow_nan=False))
