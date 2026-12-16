// C10/C12: chronological recorded participant forecast and conditional residual diffusion.
import fs from 'node:fs';
import crypto from 'node:crypto';
import {pathToFileURL} from 'node:url';
export function experiment(raw){
  const assert=(x,m)=>{if(!x)throw Error(m)};
  const avg=a=>a.reduce((s,x)=>s+x,0)/a.length,sub=(a,b)=>a.map((x,i)=>x-b[i]),add=(a,b)=>a.map((x,i)=>x+b[i]),mul=(a,k)=>a.map(x=>x*k),norm=a=>Math.hypot(...a);
  const lines=raw.trim().split(/\r?\n/);assert(lines.shift()==="timestamp,robot_x,robot_y,robot_yaw_rad,x1,y1,x2,y2,x3,y3,x4,y4,x5,y5","schema");
  let t0=null;const frames=lines.map((l,i)=>{let [stamp,...v]=l.split(",");assert(/^\d+$/.test(stamp)&&v.length===13&&v.every(x=>x.trim()!==""&&Number.isFinite(+x)),"bad row");const ns=BigInt(stamp);if(i===0)t0=ns;v=v.map(Number);return {t:Number(ns-t0)/1e9,robot:v.slice(0,2),people:Array.from({length:5},(_,j)=>v.slice(3+2*j,5+2*j))}});
  assert(frames.every((f,i)=>i===0||f.t>frames[i-1].t),"nonmonotone");
  const cuts=[0,Math.floor(frames.length*.6),Math.floor(frames.length*.8),frames.length];
  const nearest=(t)=>{let lo=0,hi=frames.length;while(lo<hi){const m=(lo+hi)>>1;if(frames[m].t<t)lo=m+1;else hi=m;}const c=[lo-1,lo].filter(i=>i>=0&&i<frames.length);return c.reduce((a,b)=>Math.abs(frames[a].t-t)<=Math.abs(frames[b].t-t)?a:b)};
  const ridge=(x,y,lambda=.01)=>{let d=x[0].length,n=x.length;
    const mu=Array.from({length:d},(_,j)=>avg(x.map(v=>v[j]))),sd=mu.map((m,j)=>Math.max(1e-8,Math.sqrt(avg(x.map(v=>(v[j]-m)**2)))));
    const xx=x.map(v=>[1,...v.map((q,j)=>(q-mu[j])/sd[j])]),k=d+1,m=y[0].length;
    const A=Array.from({length:k},(_,i)=>Array.from({length:k+m},(_,j)=>j<k?avg(xx.map(v=>v[i]*v[j]))+(i===j&&i!==0?lambda:0):avg(xx.map((v,l)=>v[i]*y[l][j-k]))));
    for(let i=0;i<k;i++){let p=i;for(let j=i+1;j<k;j++)if(Math.abs(A[j][i])>Math.abs(A[p][i]))p=j;[A[i],A[p]]=[A[p],A[i]];let q=A[i][i];assert(Math.abs(q)>1e-12,"singular");A[i]=A[i].map(v=>v/q);for(let j=0;j<k;j++)if(j!==i){q=A[j][i];A[j]=A[j].map((v,l)=>v-q*A[i][l]);}}
    const w=A.map(v=>v.slice(k));return {mu,sd,w};};
  const predict=(m,x)=>{const a=[1,...x.map((v,j)=>(v-m.mu[j])/m.sd[j])];return m.w[0].map((_,j)=>a.reduce((s,v,i)=>s+v*m.w[i][j],0))};
  const rng=(seed)=>{let s=seed>>>0;return ()=>{s=(Math.imul(s,1664525)+1013904223)>>>0;return (s+.5)/2**32}};
  const normal=(u)=>Math.sqrt(-2*Math.log(u()))*Math.cos(2*Math.PI*u());
  const bounds=[0,1].map(j=>{const a=frames.slice(0,cuts[1]).flatMap(f=>f.people.map(p=>p[j]));return [Math.floor(Math.min(...a)/.5)-4,Math.ceil(Math.max(...a)/.5)+4]});
  const nx=bounds[0][1]-bounds[0][0]+1,ny=bounds[1][1]-bounds[1][0]+1,N=nx*ny+1;
  const cell=p=>{const [x,y]=p.map((v,j)=>Math.floor(v/.5)-bounds[j][0]);return x>=0&&x<nx&&y>=0&&y<ny?y*nx+x:N-1};
  const reports=[];
  for(const H of [1,2]){
    const blocks=[];for(let b=0;b<3;b++){const group=[];for(let i=cuts[b];i<cuts[b+1];i+=10){const f=frames[i],a=nearest(f.t-.5),l=nearest(f.t-1),z=nearest(f.t+H);if(l<cuts[b]||a<=l||i<=a||z>=cuts[b+1]||z<=i||Math.abs(frames[a].t-f.t+.5)>.06||Math.abs(frames[l].t-f.t+1)>.06||Math.abs(frames[z].t-f.t-H)>.06)continue;
      const people=f.people.map((p,j)=>{const v=mul(sub(p,frames[a].people[j]),1/(f.t-frames[a].t)),vl=mul(sub(p,frames[l].people[j]),1/(f.t-frames[l].t));
      const others=f.people.map((q,k)=>({k,d:norm(sub(q,p))})).filter(q=>q.k!==j).sort((a,b)=>a.d-b.d||a.k-b.k),k=others[0].k,rel=sub(f.people[k],p),nv=mul(sub(f.people[k],frames[a].people[k]),1/(f.t-frames[a].t));
      const own=[...v,...vl],social=[...own,...rel,...sub(nv,v),...sub(f.robot,p)],cv=mul(v,H),y=sub(frames[z].people[j],p);return {p,own,social,cv,y,res:sub(y,cv)}});
      group.push({i,l,z,people});
    }assert(group.length>10,"insufficient split");blocks.push(group);}
    const [tr,ca,te]=blocks.map(b=>b.flatMap(x=>x.people));
    const own=ridge(tr.map(x=>x.own),tr.map(x=>x.res)),social=ridge(tr.map(x=>x.social),tr.map(x=>x.res));
    const models={stationary:x=>[0,0],constant_velocity:x=>x.cv,own_ridge:x=>add(x.cv,predict(own,x.own)),social_ridge:x=>add(x.cv,predict(social,x.social))};
    const metrics={};
    for(const [name,fn] of Object.entries(models)){const errors=a=>a.map(x=>norm(sub(fn(x),x.y))),cal=errors(ca).sort((a,b)=>a-b),k=Math.ceil((cal.length+1)*.9),radius=k<=cal.length?cal[k-1]:null,e=errors(te);metrics[name]={test_examples:e.length,mean_endpoint_error_m:avg(e),rmse_m:Math.sqrt(avg(e.map(v=>v*v))),calibration_radius_90_m:radius,heldout_coverage:radius===null?null:avg(e.map(v=>+(v<=radius)))};}
    // Conditional residual diffusion: 48 linear epsilon estimators; schedule fixed by a terminal signal tolerance, not test scores.
    const std=[0,1].map(j=>Math.max(1e-6,Math.sqrt(avg(tr.map(x=>x.res[j]**2)))));
    const beta=Array.from({length:48},(_,i)=>.03+i*.42/47),ab=[];beta.forEach((v,i)=>ab.push((i?ab[i-1]:1)*(1-v)));
    const terminalAlphaBar=ab.at(-1),terminalSignalAmplitude=Math.sqrt(terminalAlphaBar);
    assert(terminalAlphaBar<=1e-5,'terminal signal too large for standard-normal prior');
    // Average conditional KL bound by convexity over training residuals;
    // empirical normalized squared norm is computed from train only.
    const terminalMeanKL=.5*(terminalAlphaBar*(avg(tr.map(x=>x.res.reduce((s,v,j)=>s+(v/std[j])**2,0)))-2)-2*Math.log1p(-terminalAlphaBar));
    const u=rng(120026+H),denoisers=beta.map((_,k)=>{const xx=[],yy=[];for(const x of tr)for(let rep=0;rep<3;rep++){const e=[normal(u),normal(u)],xt=x.res.map((v,j)=>Math.sqrt(ab[k])*v/std[j]+Math.sqrt(1-ab[k])*e[j]);xx.push([...x.social,...xt]);yy.push(e);}return ridge(xx,yy);});
    const res=tr.map(x=>sub(x.y,models.social_ridge(x))),mu=[0,1].map(j=>avg(res.map(v=>v[j]))),a=Math.max(1e-12,avg(res.map(v=>(v[0]-mu[0])**2))),b=avg(res.map(v=>(v[0]-mu[0])*(v[1]-mu[1]))),c=Math.max(1e-12,avg(res.map(v=>(v[1]-mu[1])**2)));
    const L=[Math.sqrt(a),b/Math.sqrt(a),Math.sqrt(Math.max(1e-12,c-b*b/a))];
    const sample=(name,x,u)=>{if(name==="constant_velocity")return x.cv;if(name==="gaussian_social"){let z=normal(u),w=normal(u);return add(models.social_ridge(x),[mu[0]+L[0]*z,mu[1]+L[1]*z+L[2]*w]);}let z=[normal(u),normal(u)];for(let k=beta.length-1;k>=0;k--){const e=predict(denoisers[k],[...x.social,...z]),variance=k?beta[k]*(1-ab[k-1])/(1-ab[k]):0;z=z.map((v,j)=>(v-beta[k]/Math.sqrt(1-ab[k])*e[j])/Math.sqrt(1-beta[k])+Math.sqrt(variance)*(k?normal(u):0));}return add(x.cv,z.map((v,j)=>v*std[j]));};
    const occupancy={};for(const name of ["constant_velocity","gaussian_social","conditional_diffusion"]){const u=rng(260120+H),S=64;let sq=0,nll=0,pos=0,posScore=0,tp=0,fp=0,fn=0,overflow=0,personSamples=0;for(const g of blocks[2]){const truth=new Set(g.people.map(x=>cell(add(x.p,x.y)))),counts=new Array(N).fill(0);for(let s=0;s<S;s++){const seen=new Set();for(const x of g.people){const id=cell(add(x.p,sample(name,x,u)));seen.add(id);overflow+=+(id===N-1);personSamples++;}for(const id of seen)counts[id]++;}for(let id=0;id<N;id++){const p=counts[id]/S,y=+truth.has(id),q=Math.min(1-1e-6,Math.max(1e-6,p));sq+=(p-y)**2;nll-=y*Math.log(q)+(1-y)*Math.log(1-q);pos+=y;posScore+=y*p;tp+=+(p>=.5&&y);fp+=+(p>=.5&&!y);fn+=+(p<.5&&y);}}occupancy[name]={brier:sq/(blocks[2].length*N),nll:nll/(blocks[2].length*N),positive_cell_mean_probability:posScore/pos,precision:tp+fp?tp/(tp+fp):null,recall:tp/(tp+fn),tp,fp,fn,overflow_sample_fraction:overflow/personSamples};}
    reports.push({horizon_s:H,splits:blocks.map((g,i)=>({name:["train","calibration","test"][i],origins:g.length,examples:g.length*5,first_history:g[0].l,last_target:g.at(-1).z})),metrics,occupancy,trained:{own,social,diffusion:{std,beta,denoisers,terminal_alpha_bar:terminalAlphaBar,terminal_signal_amplitude:terminalSignalAmplitude,training_mean_conditional_kl_to_standard_normal_upper_bound_nats:terminalMeanKL,protocol:'terminal_signal_le_1e-5_v2'},gaussian:{mu,L}}});
  }
  return {frames:frames.length,cuts,grid:{resolution_m:.5,bounds,nx,ny,cells_with_overflow:N},reports,scope:"Single recorded scene; independent chronological blocks but correlated participants and origins. Participant-center occupancy, not whole-scene occupancy or physical collision risk. No policy or intervention."};
}
export const source={
  "repository": "anr-navware/NavWareSet-Tutorials",
  "revision": "9d00becfdd5cdc3c7eb2ad0f2ddf94d102b33ea6",
  "path": "13_poses/13_robot_and_participants.csv",
  "git_blob": "e8d926084402a79d64569c998d4cc579c5706e4c",
  "bytes": 325721,
  "sha256": "66a0e6a8ee1c6868d82b71fa8c823ebf0eed26998a19500f921d5b8bedd18679",
  "dataset_doi": "10.25666/DATAUBFC-2025-05-22",
  "paper_doi": "10.1177/02783649261447305",
  "license_note": "Public tutorial explicitly provided for research; dataset derivative card declares CC BY 4.0; original portal terms not independently checked. No source rows redistributed."
};
if(process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href){
 const bytes=fs.readFileSync(process.argv[2]);
 if(bytes.length!==source.bytes||crypto.createHash('sha256').update(bytes).digest('hex')!==source.sha256)throw Error('Source hash mismatch');
 const result=experiment(bytes.toString('ascii'));
 fs.writeFileSync(process.argv[3],JSON.stringify({source,...result},null,2)+'\n');
}
