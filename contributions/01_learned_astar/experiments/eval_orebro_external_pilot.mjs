import fs from 'node:fs';
import crypto from 'node:crypto';
import * as core from './plateau_search_core.mjs';

function evaluate(raw,models,core){
 const {grid,landmarks,alt,search,searchLazy}=core;
 const scans={}; let count=0;
 for(const line of raw.split(/\r?\n/)){
   if(!line.startsWith('FLASER '))continue;
   const a=line.trim().split(/\s+/),n=Number(a[1]);
   if(n!==181||a.length<2+n+6)throw Error('unexpected scan shape');
   const range=a.slice(2,2+n).map(Number);
   const [x,y,theta]=a.slice(2+n,5+n).map(Number);
   if(![x,y,theta,...range].every(Number.isFinite))throw Error('nonfinite scan');
   scans[count++]={x,y,theta,range};
 }
 if(!count)throw Error('empty log');
 const m=grid(JSON.stringify({map:scans}));
 if(m.largest.length<100)throw Error('insufficient connected map');
 const ds=landmarks(m).ds,k=16, ids=[...m.largest].sort((a,b)=>a-b);
 let state=20261212;const rand=()=>{state=(Math.imul(state,1664525)+1013904223)>>>0;return state/4294967296;};
 function sample(a,n){a=[...a];for(let i=0;i<n;i++){let j=i+Math.floor(rand()*(a.length-i));[a[i],a[j]]=[a[j],a[i]];}return a.slice(0,n);}
 const goals=sample(ids.filter(u=>m.nb(u).length>=2),12);
 const scorers={
 euclidean:(m,u,s,t)=>Math.hypot(u%m.w-t%m.w,Math.floor(u/m.w)-Math.floor(t/m.w))/Math.hypot(m.w,m.h),
 straight_line:(m,u,s,t)=>{let x=s%m.w,y=Math.floor(s/m.w),dx=t%m.w-x,dy=Math.floor(t/m.w)-y;return Math.abs(dx*(Math.floor(u/m.w)-y)-dy*(u%m.w-x))/Math.max(1,Math.hypot(dx,dy)*Math.hypot(m.w,m.h));},
 low_degree:(m,u)=>m.nb(u).length/4,high_degree:(m,u)=>-m.nb(u).length/4,
 low_alt_gap:(m,u,s,t,c,h)=>(h-m.man(u,t))/m.n,high_alt_gap:(m,u,s,t,c,h)=>-(h-m.man(u,t))/m.n};
 const rankers=models.folds.map(f=>{let {A,B}=f.budgets.find(b=>b.k===16).model;return {name:'learned_'+f.train_site,predict:x=>A.reduce((s,a,j)=>s+B[j]*Math.tanh(a[12]+x.reduce((t,v,l)=>t+v*a[l],0)),0)};});
 const trials=[];let executions=0;
 for(const t of goals){const gd=m.bfs(t).d, candidates=ids.filter(u=>gd[u]>=10);if(candidates.length<8)throw Error('insufficient starts');
 for(const s of sample(candidates,8)){const C=gd[s], row={s,t,cost:C,methods:{}};
 function add(name,q){executions++;if(q.cost!==C||!q.path_valid)throw Error('invalid search '+name);row.methods[name]={expanded:q.expanded,cost:q.cost,below:q.below,plateau:q.plateau,calls:q.neural_calls??q.calls??0};}
 add('classic',search(m,s,t,k,'classic',null,ds,gd,C));add('oracle',search(m,s,t,k,'oracle',null,ds,gd,C));
 for(const [name,fn] of Object.entries(scorers))add(name,search(m,s,t,k,'cheap',fn,ds,gd,C));
 for(const {name,predict} of rankers){const eager=search(m,s,t,k,'rank',{alpha:.25,predict},ds,gd,C),lazy=searchLazy(m,s,t,k,ds,predict,C);add(name,eager);add(name+'_lazy',lazy);if(eager.expanded!==lazy.expanded||eager.neural_calls!==lazy.offers||lazy.calls>lazy.offers)throw Error('lazy mismatch');}
 for(const q of Object.values(row.methods))if(q.below!==row.methods.oracle.below||q.expanded<row.methods.oracle.expanded)throw Error('oracle bound violation');
 trials.push(row);
 }}
 const base=trials.reduce((s,r)=>s+r.methods.classic.expanded,0);
 const summary=Object.keys(trials[0].methods).map(name=>{const total=trials.reduce((s,r)=>s+r.methods[name].expanded,0);return {name,mean:total/trials.length,saving_pct:100*(1-total/base),wins:trials.filter(r=>r.methods[name].expanded<r.methods.classic.expanded).length,losses:trials.filter(r=>r.methods[name].expanded>r.methods.classic.expanded).length,calls:trials.reduce((s,r)=>s+r.methods[name].calls,0)};});
 return {status:'executed_external_site_pilot',site:'Orebro (corrected CARMEN FLASER mirror)',source_commit:'aa660985d01f4ec3ebb9405a328950db4f3ad533',source_blob:'377161a5cec7cdb59786646d859eb4b49c02c2fa',model_revision:'3dfd12a9987bc9954e35ed66e39611bb8adfab8e',seed:20261212,landmarks:k,map:m.summary,goals:goals.length,queries:trials.length,executions,summary,trials,limitations:'One additional site, selected for accessible text; not preregistered or confirmatory. Corrected pose assumption and map calibration not independently audited. No raw-data redistribution, runtime, hardware or physical claims. BFS labels used only for evaluation and sampling.'};
}

const [source,model]=process.argv.slice(2);
if(!source||!model)throw Error('usage: node eval_orebro_external_pilot.mjs <orebro.gfs.log> <plateau_pairwise_mlp.json>');
function readPinned(path,sha){const b=fs.readFileSync(path);if(crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')!==sha)throw Error('blob mismatch: '+path);return b.toString('utf8');}
console.log(JSON.stringify(evaluate(readPinned(source,'377161a5cec7cdb59786646d859eb4b49c02c2fa'),JSON.parse(readPinned(model,'6f051306ca4e94a9c46a889685f1e8d48b96fa52')),core),null,2));
