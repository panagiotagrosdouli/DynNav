import fs from 'node:fs';
import crypto from 'node:crypto';
import * as core from './plateau_search_core.mjs';
import { createPlanner } from '../code/graph_context_planner.mjs';
import { createPlanner as createCached } from '../code/scalar_rank_planner.mjs';
import { createPlanner as createNumeric } from '../code/numeric_queue_scalar_planner.mjs';

function evaluate(raw,models,core,createPlanner){
 const scans={};let count=0,used=0;
 for(const line of raw.split(/\r?\n/)){
 if(!line.startsWith('FLASER '))continue;
 const a=line.trim().split(/\s+/),n=Number(a[1]);if(!Number.isInteger(n)||n<2||a.length<2+n+6)throw Error('scan shape');
 const range=a.slice(2,2+n).map(Number),[x,y,theta]=a.slice(2+n,5+n).map(Number);
 if(![x,y,theta,...range].every(Number.isFinite))throw Error('nonfinite scan');
 if(count++%20===0)scans[used++]={x,y,theta,range};
 }
 if(count<100)throw Error('unexpected scan count');
 const m=core.grid(JSON.stringify({map:scans}));if(m.largest.length<100)throw Error('small component');
 const ds=core.landmarks(m).ds,planner=createPlanner(m.w,m.h,m.g,{landmarkCount:16}),ids=[...m.largest].sort((a,b)=>a-b);
 let state=20261223;const rand=()=>{state=(Math.imul(state,1664525)+1013904223)>>>0;return state/4294967296;};
 function sample(a,n){a=[...a];if(a.length<n)throw Error('short stratum');for(let i=0;i<n;i++){let j=i+Math.floor(rand()*(a.length-i));[a[i],a[j]]=[a[j],a[i]];}return a.slice(0,n);}
 const goals=sample(ids.filter(u=>m.nb(u).length>=2),12);
 const d=Float64Array.from({length:m.n},(_,u)=>m.g[u]?m.nb(u).length/4:0),mean=(u,a)=>{const ns=m.nb(u);return ns.length?ns.reduce((s,v)=>s+a[v],0)/ns.length:0;},h=d.map((_,u)=>m.g[u]?mean(u,d):0),j=h.map((_,u)=>m.g[u]?mean(u,h):0);
 const W=models.models.find(f=>f.kind==='linear').weights.W; const coef=W.map((w,k)=>w/models.feature_scale[k]),bias=-coef.reduce((s,w,k)=>s+w*models.feature_mean[k],0);
 const predict=(f,u,t)=>{let r=bias+coef[12]*d[u]+coef[13]*h[u]+coef[14]*j[u];for(let k=0;k<12;k++)r+=coef[k]*f[k];const e=Math.hypot(u%m.w-t%m.w,Math.floor(u/m.w)-Math.floor(t/m.w))/Math.hypot(m.w,m.h);return Math.atanh(Math.max(-.999999,Math.min(.999999,.95*e+.05*Math.tanh(r))));};
 const rankers=[{name:'hybrid',predict}];
 const methods=[{name:'classic',mode:'classic'},{name:'euclidean',mode:'euclidean'},{name:'hybrid',mode:'eager',predict},{name:'hybrid_lazy',mode:'lazy',predict}];
 const cheap={
 straight_line:(m,u,s,t)=>{let x=s%m.w,y=Math.floor(s/m.w),dx=t%m.w-x,dy=Math.floor(t/m.w)-y;return Math.abs(dx*(Math.floor(u/m.w)-y)-dy*(u%m.w-x))/Math.max(1,Math.hypot(dx,dy)*Math.hypot(m.w,m.h));},
 low_degree:(m,u)=>m.nb(u).length/4,high_degree:(m,u)=>-m.nb(u).length/4,
 low_alt_gap:(m,u,s,t,c,h)=>(h-m.man(u,t))/m.n,high_alt_gap:(m,u,s,t,c,h)=>-(h-m.man(u,t))/m.n};
 let calls=0,certified=0;const rows=[];
 for(const t of goals){const gd=m.bfs(t).d;
 for(const s of sample(ids.filter(u=>gd[u]>=10),8)){
 const C=gd[s],row={s,t,cost:C,methods:{}};
 for(const a of methods){calls++;let q=planner.plan(s,t,a);if(q.status!=='found'||q.cost!==C||q.path.length!==C+1||q.path[0]!==s||q.path.at(-1)!==t||q.path.some((v,i)=>!m.g[v]||(i>0&&!m.nb(q.path[i-1]).includes(v))))throw Error('path certificate');certified++;row.methods[a.name]={cost:q.cost,expanded:q.expanded,calls:q.calls};}
 for(const [name,fn] of Object.entries(cheap)){calls++;const q=core.search(m,s,t,16,'cheap',fn,ds,gd,C);if(q.cost!==C||!q.path_valid)throw Error('cheap control');certified++;row.methods[name]={cost:q.cost,expanded:q.expanded,calls:0};}
 calls++;const q=core.search(m,s,t,16,'oracle',null,ds,gd,C);if(q.cost!==C||!q.path_valid)throw Error('oracle');certified++;row.methods.oracle={cost:q.cost,expanded:q.expanded,calls:0};
 for(const a of rankers){let e=row.methods[a.name],l=row.methods[a.name+'_lazy'];if(e.expanded!==l.expanded||e.calls<l.calls)throw Error('lazy mismatch');}
 for(const v of Object.values(row.methods))if(v.expanded<q.expanded)throw Error('oracle bound');rows.push(row);
 }}
 const occ=new Float64Array(m.n),near=new Uint8Array(m.n);for(const u of ids){let x=u%m.w,y=Math.floor(u/m.w),a=0,b=0;for(let Y=Math.max(0,y-1);Y<=Math.min(m.h-1,y+1);Y++)for(let X=Math.max(0,x-1);X<=Math.min(m.w-1,x+1);X++){b++;a+=1-m.g[Y*m.w+X];}occ[u]=a/b;near[u]=+(a>0);}
 const staticRank=new Float64Array(m.n);for(const u of ids)staticRank[u]=bias+coef[12]*d[u]+coef[13]*h[u]+coef[14]*j[u]+coef[5]*d[u]+coef[6]*(1-d[u])+coef[7]*occ[u]+coef[8]*near[u];const diag=Math.hypot(m.w,m.h);
 const scalar=(f,u,t,c,H)=>{let dx=t%m.w-u%m.w,dy=Math.floor(t/m.w)-Math.floor(u/m.w),a=Math.abs(dx),b=Math.abs(dy),e=Math.hypot(dx,dy),r=staticRank[u];r+=coef[0]*dx/100+coef[1]*dy/100+coef[2]*e/100+coef[3]*(a+b)/100+coef[4]*Math.max(a,b)/100+coef[9]*H/100+coef[10]*c/100+coef[11]*(H-a-b)/100;return Math.max(-.999999,Math.min(.999999,.95*e/diag+.05*Math.tanh(r)));};
 const sparseRank=new Map(ids.map(u=>[u,staticRank[u]]));
 const sparseScalar=(f,u,t,c,H)=>{let dx=t%m.w-u%m.w,dy=Math.floor(t/m.w)-Math.floor(u/m.w),a=Math.abs(dx),b=Math.abs(dy),e=Math.hypot(dx,dy),r=sparseRank.get(u);r+=coef[0]*dx/100+coef[1]*dy/100+coef[2]*e/100+coef[3]*(a+b)/100+coef[4]*Math.max(a,b)/100+coef[9]*H/100+coef[10]*c/100+coef[11]*(H-a-b)/100;return Math.max(-.999999,Math.min(.999999,.95*e/diag+.05*Math.tanh(r)));};
 const compactIds=Uint32Array.from(ids),compactValues=Float64Array.from(ids,u=>staticRank[u]);const compactLookup=u=>{let l=0,r=compactIds.length-1;while(l<=r){const k=(l+r)>>>1,v=compactIds[k];if(v===u)return compactValues[k];if(v<u)l=k+1;else r=k-1;}throw Error('missing compact rank');};
 const compactScalar=(f,u,t,c,H)=>{let dx=t%m.w-u%m.w,dy=Math.floor(t/m.w)-Math.floor(u/m.w),a=Math.abs(dx),b=Math.abs(dy),e=Math.hypot(dx,dy),r=compactLookup(u);r+=coef[0]*dx/100+coef[1]*dy/100+coef[2]*e/100+coef[3]*(a+b)/100+coef[4]*Math.max(a,b)/100+coef[9]*H/100+coef[10]*c/100+coef[11]*(H-a-b)/100;return Math.max(-.999999,Math.min(.999999,.95*e/diag+.05*Math.tanh(r)));};
 const originalScalar=(f,u,t,c,H)=>{let dx=t%m.w-u%m.w,dy=Math.floor(t/m.w)-Math.floor(u/m.w),a=Math.abs(dx),b=Math.abs(dy),e=Math.hypot(dx,dy),r=bias+coef[12]*d[u]+coef[13]*h[u]+coef[14]*j[u];r+=coef[0]*dx/100+coef[1]*dy/100+coef[2]*e/100+coef[3]*(a+b)/100+coef[4]*Math.max(a,b)/100+coef[5]*d[u]+coef[6]*(1-d[u])+coef[7]*occ[u]+coef[8]*near[u]+coef[9]*H/100+coef[10]*c/100+coef[11]*(H-a-b)/100;return Math.max(-.999999,Math.min(.999999,.95*e/Math.hypot(m.w,m.h)+.05*Math.tanh(r)));};
 const cached=createCached(m.w,m.h,m.g,{landmarkCount:16}),numeric=createNumeric(m.w,m.h,m.g,{landmarkCount:16});
 const adaptive=(f,u,t,c,H)=>{const dx=t%m.w-u%m.w,dy=Math.floor(t/m.w)-Math.floor(u/m.w);return H>=32?scalar(f,u,t,c,H):Math.hypot(dx,dy)/diag;};
 const gateSweep=[0,16,32,64,128,Infinity].map(threshold=>{let expanded=0,learned=0,calls=0;for(const r of rows){const q=numeric.plan(r.s,r.t,{mode:'lazy',predict:(f,u,t,c,H)=>{if(H>=threshold){learned++;return scalar(f,u,t,c,H);}return Math.hypot(t%m.w-u%m.w,Math.floor(t/m.w)-Math.floor(u/m.w))/diag;}});if(q.status!=='found'||q.cost!==r.cost||q.path.length!==r.cost+1||q.path[0]!==r.s||q.path.at(-1)!==r.t||q.path.some((v,i)=>!m.g[v]||(i>0&&!m.nb(q.path[i-1]).includes(v))))throw Error('gate certificate');expanded+=q.expanded;calls+=q.calls;}return {threshold:Number.isFinite(threshold)?threshold:'never',expanded,learned,calls};});
 const adaptiveRows=rows.map(r=>{const q=numeric.plan(r.s,r.t,{mode:'lazy',predict:adaptive});if(q.status!=='found'||q.cost!==r.cost||q.path.length!==r.cost+1||q.path[0]!==r.s||q.path.at(-1)!==r.t||q.path.some((v,i)=>!m.g[v]||(i>0&&!m.nb(q.path[i-1]).includes(v))))throw Error('adaptive certificate');return {s:r.s,t:r.t,expanded:q.expanded,calls:q.calls};});
 const timing=[];for(const r of rows){const ms={euclidean:[],hybrid_lazy:[],scalar_lazy:[],numeric_queue:[],adaptive:[],sparse:[],compact:[]};for(let k=0;k<12;k++){for(const name of (k%2?['compact','sparse','adaptive','numeric_queue','scalar_lazy','hybrid_lazy','euclidean']:['euclidean','hybrid_lazy','scalar_lazy','numeric_queue','adaptive','sparse','compact'])){const key=(name==='scalar_lazy'||name==='numeric_queue'||name==='adaptive'||name==='sparse'||name==='compact')?'hybrid_lazy':name,a=methods.find(x=>x.name===key),start=process.hrtime.bigint(),q=((name==='numeric_queue'||name==='adaptive')?numeric:name==='scalar_lazy'?cached:planner).plan(r.s,r.t,name==='scalar_lazy'?{...a,predict:scalar}:name==='numeric_queue'?{...a,predict:scalar}:name==='adaptive'?{...a,predict:adaptive}:name==='sparse'?{...a,predict:sparseScalar}:name==='compact'?{...a,predict:compactScalar}:a),elapsed=Number(process.hrtime.bigint()-start)/1e6;if(q.cost!==r.cost||q.expanded!==(name==='adaptive'?adaptiveRows[timing.length]:r.methods[key]).expanded||q.calls!==(name==='adaptive'?adaptiveRows[timing.length]:r.methods[key]).calls)throw Error('timing replay mismatch');if(k>=2)ms[name].push(elapsed);}}timing.push({s:r.s,t:r.t,ms});}
 const med=a=>{const b=[...a].sort((x,y)=>x-y);return (b[4]+b[5])/2;};const timingSummary=['euclidean','hybrid_lazy','scalar_lazy','numeric_queue','adaptive','sparse','compact'].map(name=>({name,mean_query_median_ms:timing.reduce((s,r)=>s+med(r.ms[name]),0)/timing.length}));
 const paired=timing.map(r=>({t:r.t,delta:med(r.ms.sparse)-med(r.ms.compact)}));const cluster=goals.map(t=>paired.filter(r=>r.t===t).reduce((a,r)=>a+r.delta,0)/8);let bs=20261223;const drawsTime=Array.from({length:20000},()=>cluster.reduce(a=>{bs=(Math.imul(bs,1664525)+1013904223)>>>0;return a+cluster[Math.floor(bs/4294967296*cluster.length)];},0)/cluster.length).sort((a,b)=>a-b);const pairedTiming={mean_delta_ms:cluster.reduce((a,b)=>a+b,0)/cluster.length,ci95_ms:[drawsTime[499],drawsTime[19499]]};
 const total=n=>rows.reduce((s,r)=>s+r.methods[n].expanded,0),b=total('euclidean');
 const summary=Object.keys(rows[0].methods).map(name=>({name,mean:total(name)/rows.length,saving_pct:100*(1-total(name)/b),calls:rows.reduce((s,r)=>s+r.methods[name].calls,0),wins:rows.filter(r=>r.methods[name].expanded<r.methods.euclidean.expanded).length,losses:rows.filter(r=>r.methods[name].expanded>r.methods.euclidean.expanded).length}));
 let seed=20261216;const rng=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};const groups=goals.map(t=>rows.filter(r=>r.t===t)),draws=Array.from({length:20000},()=>Array.from({length:groups.length},()=>Math.floor(rng()*groups.length)));
 const effects=['euclidean',...rankers.map(r=>r.name)].map(name=>{const sums=groups.map(g=>g.reduce(([a,b],r)=>[a+r.methods[name].expanded,b+r.methods.euclidean.expanded],[0,0]));const values=draws.map(d=>{let a=0,b=0;for(let i of d){a+=sums[i][0];b+=sums[i][1];}return 100*(1-a/b);}).sort((a,b)=>a-b);return {name,percentile_95_ci:[values[499],values[19499]]};});
 return {status:'executed_frozen_hybrid_transfer',site:'MIT Killian',source_commit:'d469252f5b33e574bd239ad2625779497ac1d4cc',source_blob:'03a63eb3a12c0666b3e772ed1e70f52493ae8fd1',source_scans:count,used_scans:used,scan_stride:20,seed:20261223,landmarks:16,map:m.summary,landmark_bytes:planner.metadata.landmarkBytes,queries:rows.length,goal_clusters:12,searches:calls,certified,summary,effects,gateSweep,adaptiveRows,adaptiveMeanExpanded:adaptiveRows.reduce((a,r)=>a+r.expanded,0)/rows.length,timing,timingSummary,pairedTiming,compact_bytes:compactIds.byteLength+compactValues.byteLength,sparse_entries:sparseRank.size,sparse_payload_lower_bound_bytes:sparseRank.size*16,static_feature_bytes:d.byteLength+h.byteLength+j.byteLength+occ.byteLength+near.byteLength+staticRank.byteLength,bootstrap_draws:20000,rows,limitations:'Raw recorded first FLASER pose triplets, not corrected trajectory; nominal 180 degree FOV shared core approximation for recorded beams. Every twentieth scan, then shared core every second beam. Map geometry is uncalibrated and subject to drift; not a physical trial; dataset provenance overlap requires audit. Conditional within-site intervals, no site-level generalization.'};
}

const args=process.argv.slice(2),pins=["03a63eb3a12c0666b3e772ed1e70f52493ae8fd1"];if(args.length!==2)throw Error('usage: node audit_adaptive_gate_killian.mjs <mit-killian.clf> <models.json>');
const data=args.map((file,i)=>{const b=fs.readFileSync(file);if(i===0&&crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')!==pins[i])throw Error('blob mismatch');return b.toString('utf8');});
console.log(JSON.stringify(evaluate(data[0],JSON.parse(data[1]),core,createPlanner),null,2));
