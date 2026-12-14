import fs from 'node:fs';
import crypto from 'node:crypto';
import * as core from './plateau_search_core.mjs';
import {createPlanner} from '../code/optimal_grid_planner.mjs';
function experiment(raw,refs,core,createPlanner){
 function reconstruct(raw,kind){
  if(kind==='json')return core.grid(raw);
  const scans={};let count=0,used=0;
  for(const line of raw.split(/\r?\n/)){
   if(kind==='mit'&&!line.startsWith('ROBOTLASER1 ')||kind==='orebro'&&!line.startsWith('FLASER '))continue;
   const a=line.trim().split(/\s+/),n=Number(a[kind==='mit'?8:1]),offset=kind==='mit'?9:2;
   if(n!==(kind==='mit'?361:181))throw Error('scan size');
   if(kind==='mit'&&(Math.abs(Number(a[2])+Math.PI/2)>1e-5||Math.abs(Number(a[3])-Math.PI)>1e-5||Math.abs(Number(a[4])-Math.PI/360)>1e-5))throw Error('scan geometry');
   const range=a.slice(offset,offset+n).map(Number),rem=kind==='mit'?Number(a[offset+n]):0,pos=offset+n+(kind==='mit'?1+rem:0);
   if(!Number.isInteger(rem)||rem<0||a.length<pos+6)throw Error('pose fields');
   const [x,y,theta]=a.slice(pos,pos+3).map(Number);
   if(![x,y,theta,...range].every(Number.isFinite))throw Error('nonfinite');
   if(count++%(kind==='mit'?3:1)===0)scans[used++]={x,y,theta,range};
  }
  if(count!==(kind==='mit'?1988:237))throw Error('scan count');
  return core.grid(JSON.stringify({map:scans}));
 }
 let seed=20261218;const rng=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};
 function sample(a,k){a=[...a];for(let i=0;i<k;i++){let j=i+Math.floor(rng()*(a.length-i));[a[i],a[j]]=[a[j],a[i]];}return a.slice(0,k);}
 function validate(m,s,t,exact,q){if(q.status!=='found'||q.cost!==exact||q.path.length!==exact+1||q.path[0]!==s||q.path.at(-1)!==t||q.path.some((v,i)=>!m.g[v]||(i&&!m.nb(q.path[i-1]).includes(v))))throw Error('path certificate');}
 const train=[],trainSites=[];let checks=0;
 for(let i=0;i<2;i++){
  const m=reconstruct(raw[i],'json'),pl=createPlanner(m.w,m.h,m.g),queries=[];
  for(const t of sample(m.largest,24)){
   const d=m.bfs(t).d,eligible=m.largest.filter(s=>d[s]>=20);if(!eligible.length)throw Error('short goal');
   const s=sample(eligible,1)[0],F=pl.landmarkFeatures(s,t),loss=[];
   for(let l=0;l<F.length;l++){const q=pl.plan(s,t,{mode:'euclidean',landmarkIndices:[l]});validate(m,s,t,d[s],q);checks++;loss.push(Math.log(q.expanded));}
   const mean=loss.reduce((a,b)=>a+b,0)/loss.length;
   for(let l=0;l<F.length;l++)train.push({x:F[l],y:loss[l]-mean});
   queries.push({s,t,cost:d[s],single_landmark_log_expansions:loss});
  }
  trainSites.push({name:i?'MIT CSAIL development':'Intel development',map:m.summary,queries});
 }
 const D=8,mu=Array(D).fill(0),scale=Array(D).fill(0),w=Array(D).fill(0);
 for(const {x} of train)for(let j=0;j<D;j++)mu[j]+=x[j]/train.length;
 for(const {x} of train)for(let j=0;j<D;j++)scale[j]+=(x[j]-mu[j])**2/train.length;
 for(let j=0;j<D;j++)scale[j]=Math.max(.01,Math.sqrt(scale[j]));
 const norm=x=>x.map((v,j)=>(v-mu[j])/scale[j]),dot=(a,b)=>a.reduce((s,v,j)=>s+v*b[j],0);
 const samples=train.map(({x,y})=>({x:norm(x),y}));
 const mse=()=>samples.reduce((s,{x,y})=>s+(dot(w,x)-y)**2,0)/samples.length;
 const before=mse();
 for(let epoch=0;epoch<400;epoch++){
  const grad=Array(D).fill(0);
  for(const {x,y} of samples){const e=dot(w,x)-y;for(let j=0;j<D;j++)grad[j]+=e*x[j]/samples.length;}
  for(let j=0;j<D;j++)w[j]-=.03*(grad[j]+.01*w[j]);
 }
 const after=mse();if(!Number.isFinite(after))throw Error('nonfinite training');
 const tests=[];
 for(let i=0;i<2;i++){
  const m=reconstruct(raw[2+i],i?'orebro':'mit'),ref=refs[i];
  if(JSON.stringify(m.summary)!==JSON.stringify(ref.map))throw Error('map identity');
  const pl=createPlanner(m.w,m.h,m.g),rows=[];
  for(const r of (ref.rows??ref.trials)){
   const exact=m.bfs(r.t).d[r.s];if(exact!==r.cost)throw Error('reference mismatch');
   const F=pl.landmarkFeatures(r.s,r.t),ids=F.map((_,j)=>j),gap=[...ids].sort((a,b)=>F[b][0]-F[a][0]||a-b),learned=[...ids].sort((a,b)=>dot(w,norm(F[a]))-dot(w,norm(F[b]))||a-b);
   const methods={full16:ids,fixed4:ids.slice(0,4),gap4:gap.slice(0,4),learned4:learned.slice(0,4),fixed8:ids.slice(0,8),gap8:gap.slice(0,8),learned8:learned.slice(0,8)};
   const row={s:r.s,t:r.t,cost:exact,methods:{}};
   for(const [name,indices] of Object.entries(methods)){
    const q=pl.plan(r.s,r.t,{mode:'euclidean',landmarkIndices:indices});validate(m,r.s,r.t,exact,q);checks++;
    row.methods[name]={expanded:q.expanded,indices};
   }
   if(row.methods.full16.expanded!==(r.methods.ALT16_euclidean??r.methods.euclidean).expanded)throw Error('full reference mismatch');
   rows.push(row);
  }
  const total=name=>rows.reduce((s,r)=>s+r.methods[name].expanded,0),b=total('full16');
  const summary=Object.keys(rows[0].methods).map(name=>({name,mean_expansions:total(name)/rows.length,change_vs_full16_pct:100*(total(name)/b-1)}));
  const groups=[...new Set(rows.map(r=>r.t))].map(t=>rows.filter(r=>r.t===t)),resamples=Array.from({length:10000},()=>groups.map(()=>Math.floor(rng()*groups.length)));
  const effects=[4,8].map(k=>{const sums=groups.map(g=>g.reduce(([a,b],r)=>[a+r.methods['learned'+k].expanded,b+r.methods['gap'+k].expanded],[0,0]));const v=resamples.map(d=>{let a=0,b=0;for(const j of d){a+=sums[j][0];b+=sums[j][1];}return 100*(1-a/b);}).sort((a,b)=>a-b);return {k,saving_vs_gap_pct:100*(1-total('learned'+k)/total('gap'+k)),ci95:[v[249],v[9749]]};});
  tests.push({site:i?'Orebro':'MIT third floor',map:m.summary,queries:rows.length,summary,effects,rows});
 }
 return {status:'executed_exploratory_learned_landmark_selection',seed:20261218,training:{sites:trainSites,labels:train.length,epochs:400,initial_mse:before,final_mse:after,weights:w,mean:mu,scale},tests,checks,limitations:'All four recorded-derived maps exposed. MIT institution shared between development and evaluation. Labels are single-landmark search expansions, not physical measurements. All 16 distance tables stored; subsets reduce number of bound terms per heuristic evaluation, not memory or proven elapsed time. One training seed. Descriptive within-map bootstrap only.'};
}
const pins=["3017aff0d227860e611cff1370e3d43d3d2488be","70e4652a40b1f28e9f2f221b98655bdeafefc587","e6dc6aaceb44eaca7b628e59cfff9646ef15205b","377161a5cec7cdb59786646d859eb4b49c02c2fa","b82db4f3a31068090cafd682236c9bada97764c6","a9a1afba6142cc13318b95f770ac31ddde5309d4"];const args=process.argv.slice(2);if(args.length!==6)throw Error('usage: node eval_learned_landmark_selection.mjs intel.json csail.json mit.log orebro.log mit_reference.json orebro_reference.json');const data=args.map((file,i)=>{const b=fs.readFileSync(file);if(crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')!==pins[i])throw Error('blob mismatch '+i);return b.toString('utf8');});console.log(JSON.stringify(experiment(data.slice(0,4),data.slice(4).map(x=>JSON.parse(x)),core,createPlanner),null,2));
