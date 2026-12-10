import fs from 'node:fs';
import crypto from 'node:crypto';
import path from 'node:path';
const metadata={
  "contribution": "C16",
  "date": "2026-12-10",
  "source": {
    "repository": "1988kramer/UTIAS-practice",
    "ref": "ed9ec8192b803c90aa0335b6c77850f17e5e8f4c",
    "original": "https://asrl.utias.utoronto.ca/datasets/mrclam/",
    "manifest": [
      {
        "path": "MRCLAM_Dataset1/Robot1_Groundtruth.dat",
        "sha": "637aaf3a208a87d7825ed56aa8ee67bd058e52ab",
        "bytes": 4582218,
        "robot": 1,
        "type": "gt"
      },
      {
        "path": "MRCLAM_Dataset1/Robot1_Odometry.dat",
        "sha": "b81761b0665cd7ffc19e8fb2b925d8a3ff7711bd",
        "bytes": 3328485,
        "robot": 1,
        "type": "od"
      },
      {
        "path": "MRCLAM_Dataset1/Robot2_Groundtruth.dat",
        "sha": "9df50a46074d8dc541148fa4e40c8e4385a56bff",
        "bytes": 4877839,
        "robot": 2,
        "type": "gt"
      },
      {
        "path": "MRCLAM_Dataset1/Robot2_Odometry.dat",
        "sha": "825c939aed1c6bc7a7860ea0775e4f2f5d4301db",
        "bytes": 3224309,
        "robot": 2,
        "type": "od"
      },
      {
        "path": "MRCLAM_Dataset1/Robot3_Groundtruth.dat",
        "sha": "f4ac198ed36495f26f5902ced5731d104eba4317",
        "bytes": 5000487,
        "robot": 3,
        "type": "gt"
      },
      {
        "path": "MRCLAM_Dataset1/Robot3_Odometry.dat",
        "sha": "3bcd4bffdba80f19ba60188bfe069af70fef58ce",
        "bytes": 3310159,
        "robot": 3,
        "type": "od"
      },
      {
        "path": "MRCLAM_Dataset1/Robot4_Groundtruth.dat",
        "sha": "20777318eae36b45b5dce5fb9c2bc0c0878b47c8",
        "bytes": 5126974,
        "robot": 4,
        "type": "gt"
      },
      {
        "path": "MRCLAM_Dataset1/Robot4_Odometry.dat",
        "sha": "f4453a1b6ff821856461b6d0ad49862792dcc7c5",
        "bytes": 3400633,
        "robot": 4,
        "type": "od"
      },
      {
        "path": "MRCLAM_Dataset1/Robot5_Groundtruth.dat",
        "sha": "105db567b2a40a6dfaadca537e02cf42915edee0",
        "bytes": 4801688,
        "robot": 5,
        "type": "gt"
      },
      {
        "path": "MRCLAM_Dataset1/Robot5_Odometry.dat",
        "sha": "b9e1822a8632dab15c8b1a004a1fa9e01b39e305",
        "bytes": 3424909,
        "robot": 5,
        "type": "od"
      }
    ]
  },
  "method": "Five leave-one-physical-robot-out folds; four clients per fold, 60 communication rounds, local full-batch gradient steps 1/5/20, fixed feature scales, L2=.01, learning rate=.05; constant twist residual prediction for one second; centralized optimizer gets same number of gradient steps, weighted and uniform FedAvg. Gradient sufficient statistics are calculated locally in this single-process emulation. No future measurements used as inputs.",
  "limitations": [
    "One MR.CLAM session; known initial reference pose, same dataset as C13 and previous C16",
    "No network execution, secure aggregation, privacy guarantee, or original C16 architecture; logical float64 payload excludes protocol overhead",
    "Mirror byte counts verified in JS; blob hashes checked only in standalone CLI; original archive identity/license pending",
    "Exploratory hyperparameters, no independent validation set or confidence intervals; standalone CLI/CI pending"
  ]
};
function evaluate(data){
 const wrap=x=>Math.atan2(Math.sin(x),Math.cos(x));
 function parse(f){const rows=f.content.split(/\r?\n/).filter(s=>s.trim()&&!s.startsWith("#")).map(s=>s.trim().split(/\s+/).map(Number));if(rows.length<10000||rows.some((r,i)=>r.length!==(f.type==="gt"?4:3)||r.some(x=>!Number.isFinite(x))||(i>0&&r[0]<rows[i-1][0])))throw Error("bad source "+f.path);return rows}
 function prior(a,t){let l=0,h=a.length;while(l<h){let m=(l+h)>>1;if(a[m][0]<=t)l=m+1;else h=m}return l?a[l-1]:null}
 function nearest(a,t){let l=0,h=a.length;while(l<h){let m=(l+h)>>1;if(a[m][0]<t)l=m+1;else h=m}return l===0?a[0]:l===a.length?a.at(-1):Math.abs(a[l][0]-t)<Math.abs(a[l-1][0]-t)?a[l]:a[l-1]}
 function delta(a,b){let x=b[1]-a[1],y=b[2]-a[2];return [x*Math.cos(a[3])+y*Math.sin(a[3]),-x*Math.sin(a[3])+y*Math.cos(a[3]),wrap(b[3]-a[3])]}
 function twist(v,w){return Math.abs(w)<1e-8?[v,0,w]:[v*Math.sin(w)/w,v*(1-Math.cos(w))/w,wrap(w)]}
 const clients=Array.from({length:5},(_,i)=>{let id=i+1,gt=parse(data.find(f=>f.robot===id&&f.type==="gt")),od=parse(data.find(f=>f.robot===id&&f.type==="od")),rows=[];for(let t=Math.ceil(Math.max(gt[0][0],od[0][0]));t<=Math.floor(Math.min(gt.at(-1)[0],od.at(-1)[0]))-1;t++){let a=prior(gt,t),b=nearest(gt,t+1),c=prior(od,t);if(!a||!c||t-a[0]>.05||t-c[0]>.1||Math.abs(b[0]-t-1)>.05)continue;let [v,w]=c.slice(1),y=delta(a,b),base=twist(v,w);rows.push({x:[v,w,v*Math.abs(w),w*Math.abs(w)],y:y.map((z,k)=>k===2?wrap(z-base[k]):z-base[k]),base,truth:y})}if(rows.length<1000)throw Error("too few origins");return {id,gt:gt.length,od:od.length,rows}});
 const methods=["constant_twist","centralized","fedavg_weighted","fedavg_uniform"],stepsList=[1,5,20],rounds=60,d=5,q=3,lambda=.01,lr=.05;
 const init=()=>Array.from({length:q},()=>Array(d).fill(0));
 const blank=()=>({n:0,translation_sq:0,heading_sq:0});
 const summary=m=>({n:m.n,translation_rmse_m:Math.sqrt(m.translation_sq/m.n),heading_rmse_rad:Math.sqrt(m.heading_sq/m.n)});
 const pooled=Object.fromEntries(stepsList.map(s=>[s,Object.fromEntries(methods.map(m=>[m,blank()]))]));
 let folds=[];
 for(const test of clients){
  const train=clients.filter(c=>c.id!==test.id);
  // Fixed physical scales avoid sharing client feature moments.
  const features=r=>[1,r.x[0]/.5,r.x[1]/1,r.x[2]/.5,r.x[3]/1];
  function stats(rows){let A=Array.from({length:d},()=>Array(d).fill(0)),B=init();for(let r of rows){let x=features(r);for(let i=0;i<d;i++){for(let j=0;j<d;j++)A[i][j]+=x[i]*x[j]/rows.length;for(let k=0;k<q;k++)B[k][i]+=r.y[k]*x[i]/rows.length}}return {A,B,n:rows.length}}
  const statsC=train.map(c=>stats(c.rows)),total=statsC.reduce((s,c)=>s+c.n,0),weights=statsC.map(c=>c.n/total);
  const all={A:Array.from({length:d},(_,i)=>Array.from({length:d},(_,j)=>statsC.reduce((a,c,k)=>a+weights[k]*c.A[i][j],0))),B:Array.from({length:q},(_,k)=>Array.from({length:d},(_,i)=>statsC.reduce((a,c,j)=>a+weights[j]*c.B[k][i],0)))};
  function gd(W,S,n){for(let s=0;s<n;s++)W=W.map((row,k)=>row.map((v,i)=>v-lr*(S.A[i].reduce((z,a,j)=>z+a*row[j],0)-S.B[k][i]+(i?lambda*v:0))));return W}
  function avg(W,wt){return Array.from({length:q},(_,k)=>Array.from({length:d},(_,i)=>W.reduce((s,w,j)=>s+wt[j]*w[k][i],0)))}
  const configs=[];
  for(const steps of stepsList){
    let central=init(),weighted=init(),uniform=init();
    for(let r=0;r<rounds;r++){central=gd(central,all,steps);weighted=avg(statsC.map(c=>gd(weighted,c,steps)),weights);uniform=avg(statsC.map(c=>gd(uniform,c,steps)),weights.map(()=>1/weights.length))}
    const models={constant_twist:init(),centralized:central,fedavg_weighted:weighted,fedavg_uniform:uniform};let met=Object.fromEntries(methods.map(m=>[m,blank()]));
    for(const row of test.rows){let x=features(row);for(let m of methods){let residual=models[m].map(w=>w.reduce((s,a,j)=>s+a*x[j],0)),p=row.base.map((a,k)=>a+residual[k]),e=(p[0]-row.truth[0])**2+(p[1]-row.truth[1])**2,h=wrap(p[2]-row.truth[2])**2;for(let z of [met[m],pooled[steps][m]]){z.n++;z.translation_sq+=e;z.heading_sq+=h}}}
    const max_weight_delta=Math.max(...central.flat().map((a,i)=>Math.abs(a-weighted.flat()[i])));
    configs.push({local_steps:steps,rounds,metrics:Object.fromEntries(methods.map(m=>[m,summary(met[m])])),models,max_weight_delta_central_vs_weighted:max_weight_delta,logical_model_payload_bytes:rounds*train.length*2*q*d*8})
  }
  folds.push({test_robot:test.id,train_clients:train.map(c=>({id:c.id,n:c.rows.length})),test_origins:test.rows.length,configs});
 }
 return {clients:clients.map(c=>({id:c.id,groundtruth_rows:c.gt,odometry_rows:c.od,origins:c.rows.length})),folds,pooled:Object.fromEntries(stepsList.map(s=>[s,Object.fromEntries(methods.map(m=>[m,summary(pooled[s][m])]))]))};
}
const root=process.argv[2];const data=[];for(const m of metadata.source.manifest){let content;if(root)content=fs.readFileSync(path.join(root,m.path),'utf8');else{let r=await fetch('https://raw.githubusercontent.com/'+metadata.source.repository+'/'+metadata.source.ref+'/'+m.path);if(!r.ok)throw Error('download '+r.status);content=await r.text()}let b=Buffer.from(content,'utf8'),sha=crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex');if(b.length!==m.bytes||sha!==m.sha)throw Error('source identity mismatch '+m.path);data.push({...m,content})}
console.log(JSON.stringify({...metadata,results:evaluate(data)},null,2));
