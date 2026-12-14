import fs from 'node:fs';
import crypto from 'node:crypto';
function evaluate(raw){
 const lines=raw.trim().split(/\r?\n/);if(lines.shift()!=="timestamp,robot_x,robot_y,robot_yaw_rad,x1,y1,x2,y2,x3,y3,x4,y4,x5,y5")throw Error("bad header");
 const frames=lines.map((l,i)=>{const a=l.split(","),v=a.slice(1).map(x=>x.trim()===""?NaN:Number(x));if(a.length!==14||!/^\d+$/.test(a[0])||v.some(x=>!Number.isFinite(x)))throw Error("invalid frame "+i);return {ns:BigInt(a[0]),p:Array.from({length:5},(_,j)=>v.slice(3+j*2,5+j*2))}});
 const dt=(a,b)=>Number(a.ns-b.ns)/1e9;if(frames.some((f,i)=>i&&dt(f,frames[i-1])<=0))throw Error("timestamp order");
 let seed=120026;const uniform=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return (seed+.5)/4294967296},normal=()=>Math.sqrt(-2*Math.log(uniform()))*Math.cos(2*Math.PI*uniform());
 const cut=Math.floor(.6*frames.length),T=20,N=64,res=.5,betas=Array.from({length:T},(_,i)=>.02+.28*i/(T-1)),alphas=betas.map(b=>1-b),ab=[];alphas.forEach((v,i)=>ab.push(v*(i?ab[i-1]:1)));
 const trainPoints=frames.slice(0,cut).flatMap(f=>f.p),lo=[0,1].map(k=>Math.floor((Math.min(...trainPoints.map(p=>p[k]))-2)/res)),hi=[0,1].map(k=>Math.ceil((Math.max(...trainPoints.map(p=>p[k]))+2)/res)),nx=hi[0]-lo[0]+1,ny=hi[1]-lo[1]+1,nc=nx*ny+1;
 function cell(p){const x=Math.floor(p[0]/res)-lo[0],y=Math.floor(p[1]/res)-lo[1];return x<0||x>=nx||y<0||y>=ny?nc-1:y*nx+x}
 function origins(h){
  const out=[];for(let i=5;i<frames.length;i+=10){const a=frames[i],b=frames[i-5],d=dt(a,b);if(d<.4||d>.6)continue;let j=i+1;while(j<frames.length&&dt(frames[j],a)<h)j++;if(j>=frames.length)break;if(Math.abs(dt(frames[j-1],a)-h)<Math.abs(dt(frames[j],a)-h))j--;const u=dt(frames[j],a);if(Math.abs(u-h)>.08)continue;let ex=a.p.map((p,k)=>{const v=p.map((x,q)=>(x-b.p[k][q])/d),delta=frames[j].p[k].map((x,q)=>x-p[q]);return {p,v,delta}});out.push({i,j,examples:ex,target:frames[j].p})}
  return {train:out.filter(o=>o.j<cut),test:out.filter(o=>o.i-5>=cut)}
 }
 function solve(A,b){
  const M=A.map((r,i)=>[...r,b[i]]),n=b.length;
  for(let i=0;i<n;i++){let p=i;for(let j=i+1;j<n;j++)if(Math.abs(M[j][i])>Math.abs(M[p][i]))p=j;[M[i],M[p]]=[M[p],M[i]];if(Math.abs(M[i][i])<1e-10)throw Error("singular");let s=M[i][i];for(let j=i;j<=n;j++)M[i][j]/=s;for(let k=0;k<n;k++)if(k!==i){let f=M[k][i];for(let j=i;j<=n;j++)M[k][j]-=f*M[i][j]}}
  return M.map(r=>r[n])
 }
 function fit(ex,h){
  const residuals=ex.map(e=>e.delta.map((x,k)=>x-h*e.v[k])),mean=[0,1].map(k=>residuals.reduce((s,x)=>s+x[k],0)/ex.length),sd=mean.map((m,k)=>Math.max(.001,Math.sqrt(residuals.reduce((s,x)=>s+(x[k]-m)**2,0)/ex.length))),vm=[0,1].map(k=>ex.reduce((s,e)=>s+e.v[k],0)/ex.length),vs=vm.map((m,k)=>Math.max(.001,Math.sqrt(ex.reduce((s,e)=>s+(e.v[k]-m)**2,0)/ex.length)));
  const cond=v=>v.map((x,k)=>(x-vm[k])/vs[k]);
  const weights=[];let trainNoiseMSE=[];
  for(let t=0;t<T;t++){
   const A=Array.from({length:5},()=>Array(5).fill(0)),B=Array.from({length:2},()=>Array(5).fill(0)),train=[];
   for(let repeat=0;repeat<3;repeat++)for(let i=0;i<ex.length;i++){
    const eps=[normal(),normal()],z=residuals[i].map((x,k)=>(x-mean[k])/sd[k]),xt=z.map((v,k)=>Math.sqrt(ab[t])*v+Math.sqrt(1-ab[t])*eps[k]),x=[1,...xt,...cond(ex[i].v)];train.push({x,eps});for(let j=0;j<5;j++){for(let k=0;k<5;k++)A[j][k]+=x[j]*x[k];for(let q=0;q<2;q++)B[q][j]+=x[j]*eps[q]}
   }
   for(let j=1;j<5;j++)A[j][j]+=.01*train.length;const w=B.map(b=>solve(A,b));weights.push(w);let sq=0;for(let r of train)for(let k=0;k<2;k++)sq+=(w[k].reduce((s,v,j)=>s+v*r.x[j],0)-r.eps[k])**2;trainNoiseMSE.push(sq/(2*train.length))
  }
  const cov=residuals.reduce((s,e)=>s+(e[0]-mean[0])*(e[1]-mean[1]),0)/ex.length,rho=Math.max(-.999,Math.min(.999,cov/(sd[0]*sd[1])));
  function diffusion(v){
   let x=[normal(),normal()],c=cond(v);
   for(let t=T-1;t>=0;t--){const f=[1,...x,...c],eps=weights[t].map(w=>w.reduce((s,a,j)=>s+a*f[j],0)),prev=t?ab[t-1]:1,varpost=betas[t]*(1-prev)/(1-ab[t]);x=x.map((z,k)=>(z-betas[t]*eps[k]/Math.sqrt(1-ab[t]))/Math.sqrt(alphas[t])+(t?Math.sqrt(varpost)*normal():0))}
   return x.map((z,k)=>z*sd[k]+mean[k])
  }
  function gaussian(){const z=normal(),w=normal();return [mean[0]+sd[0]*z,mean[1]+sd[1]*(rho*z+Math.sqrt(1-rho*rho)*w)]}
  return {weights,mean,sd,vm,vs,rho,trainNoiseMSE,diffusion,gaussian};
 }
 const methods=["persistence","constant_velocity","gaussian_residual","conditional_diffusion"],reports=[];
 for(let h of [1,2]){
  const {train,test}=origins(h);if(!train.length||!test.length)throw Error("empty split");const model=fit(train.flatMap(o=>o.examples),h),stats=Object.fromEntries(methods.map(m=>[m,{brier:0,nll:0,posProb:0,positive:0,tp:0,fp:0,fn:0,overflow:0}]));
  for(let o of test){
   const target=new Set(o.target.map(cell));
   for(let m of methods){
    let counts=new Float64Array(nc),n=m==="persistence"||m==="constant_velocity"?1:N;
    for(let k=0;k<n;k++){let occupied=new Set(o.examples.map(e=>{if(m==="persistence")return cell(e.p);let r=m==="gaussian_residual"?model.gaussian():m==="conditional_diffusion"?model.diffusion(e.v):[0,0];return cell(e.p.map((x,j)=>x+h*e.v[j]+r[j]))}));for(let c of occupied)counts[c]++}
    let s=stats[m];for(let c=0;c<nc;c++){let p=counts[c]/n,y=Number(target.has(c));s.brier+=(p-y)**2;const q=Math.max(1e-6,Math.min(1-1e-6,p));s.nll-=y?Math.log(q):Math.log(1-q);if(y){s.posProb+=p;s.positive++}if(p>=.5){if(y)s.tp++;else s.fp++}else if(y)s.fn++}s.overflow+=counts[nc-1]/n;
   }
  }
  reports.push({horizon_s:h,train_origins:train.length,test_origins:test.length,train_person_examples:train.length*5,test_person_examples:test.length*5,first_train_origin:train[0].i,last_train_target:train.at(-1).j,first_test_history:test[0].i-5,observed_overflow_origins:test.filter(o=>o.target.some(p=>cell(p)===nc-1)).length,metrics:Object.fromEntries(methods.map(m=>{const s=stats[m];return [m,{brier:s.brier/(test.length*nc),nll:s.nll/(test.length*nc),mean_probability_on_occupied:s.posProb/s.positive,recall_at_half:s.tp/(s.tp+s.fn),precision_at_half:s.tp+s.fp?s.tp/(s.tp+s.fp):null,positive_cells:s.positive,predicted_overflow_rate:s.overflow/test.length,tp:s.tp,fp:s.fp,fn:s.fn}]})),trained_parameters:{weights:model.weights,residual_mean:model.mean,residual_sd:model.sd,velocity_mean:model.vm,velocity_sd:model.vs,residual_correlation:model.rho,noise_fit_mse_by_step:model.trainNoiseMSE}});
 }
 return {frames:frames.length,split_index:cut,grid:{resolution_m:res,lo,hi,nx,ny,cells_including_overflow:nc},diffusion:{steps:T,samples:N,betas,alpha_bar:ab,seed:120026},reports}
}
const metadata={
  "contribution": "C12",
  "date": "2026-12-10",
  "evidence_class": "trained_small_conditional_diffusion_on_authentic_annotated_pedestrian_tracks",
  "source": {
    "repository": "anr-navware/NavWareSet-Tutorials",
    "ref": "9d00becfdd5cdc3c7eb2ad0f2ddf94d102b33ea6",
    "path": "13_poses/13_robot_and_participants.csv",
    "sha": "e8d926084402a79d64569c998d4cc579c5706e4c",
    "bytes": 325721,
    "scene": 13
  },
  "protocol": {
    "chronological_train_fraction": 0.6,
    "origin_stride_frames": 10,
    "velocity_lookback_frames": 5,
    "horizons_s": [
      1,
      2
    ],
    "grid_resolution_m": 0.5,
    "grid_bounds": "training positions plus 2 m margin; extra overflow bin",
    "noise_draws_per_training_example_per_step": 3,
    "ridge": 0.01
  },
  "limitations": [
    "One recorded NavWareSet scene shared with C10. This is participant-center occupancy, not whole-scene LiDAR occupancy or obstacle footprint; no independent scene or social-condition validation.",
    "Small linear conditional epsilon estimator per diffusion timestep, trained by ridge normal equations on standardized future displacement residuals; DDPM reverse sampling. Gaussian residual comparator uses learned full 2D covariance. Independent person sampling ignores interaction and joint dependence; original C12 NumPy ScoreNetwork/PyTorch denoiser not executed.",
    "Grid dimensions chosen from training only, 0.5 m cells, out-of-bounds mapped to one overflow bin. Sparse-grid scores dominated by free cells; also report occupied-cell probability and recall. Fixed 64 samples, single seed, no independent confidence intervals. Public annotations; no raw source rows redistributed; license/calibration/CLI/CI not independently verified.",
    "No physical actuation, calibrated collision risk, path planning, or safety guarantees."
  ],
  "physical_robot_trials": 0
};
const b=fs.readFileSync(process.argv[2]);if(b.length!==metadata.source.bytes||crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')!==metadata.source.sha)throw Error('source identity mismatch');
fs.writeFileSync(process.argv[3],JSON.stringify({...metadata,...evaluate(b.toString('utf8'))},null,2)+'\n');
