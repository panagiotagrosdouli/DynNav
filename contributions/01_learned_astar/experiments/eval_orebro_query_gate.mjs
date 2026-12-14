import fs from 'node:fs';
import crypto from 'node:crypto';
import os from 'node:os';
import { performance } from 'node:perf_hooks';
import * as core from './plateau_search_core.mjs';

function features(s,t){
 const dx=Math.abs(s[0]-t[0]),dy=Math.abs(s[1]-t[1]),d=dx+dy;
 return [dx/100,dy/100,d/100,Math.min(dx,dy)/Math.max(1,d)];
}
function fit(development){
 const rows=development.folds.flatMap(f=>f.budgets.find(b=>b.k===16).trials.map(r=>({x:features(r.start,r.goal),y:Math.max(-1,Math.min(1,1-r.learned_anchor/r.methods.euclidean))})));
 if(rows.length!==144)throw Error('unexpected development count');
 const mean=rows[0].x.map((_,j)=>rows.reduce((s,r)=>s+r.x[j],0)/rows.length);
 const sd=mean.map((v,j)=>Math.max(1e-8,Math.sqrt(rows.reduce((s,r)=>s+(r.x[j]-v)**2,0)/rows.length)));
 const standardize=x=>[1,...x.map((v,j)=>(v-mean[j])/sd[j])];
 const x=rows.map(r=>standardize(r.x)),w=Array(5).fill(0);
 for(let step=0;step<1000;step++){const grad=Array(5).fill(0);for(let i=0;i<rows.length;i++){const e=x[i].reduce((s,v,j)=>s+v*w[j],0)-rows[i].y;for(let j=0;j<w.length;j++)grad[j]+=e*x[i][j]/rows.length;}for(let j=0;j<w.length;j++)w[j]-=.03*(grad[j]+(j?.1*w[j]:0));}
 const predict=z=>standardize(z).reduce((s,v,j)=>s+v*w[j],0);
 return {predict,parameters:{mean,sd,w,threshold:.05,training_rows:rows.length,target:'clipped relative expansion savings over Euclidean; no time labels'}};
}
function run(raw,models,development,external,core,clock=()=>Date.now(),withTiming=false){
 const {grid,landmarks,search,searchLazy}=core, gate=fit(development),scans={};let count=0;
 const pre=clock();
 for(const line of raw.split(/\r?\n/)){if(!line.startsWith('FLASER '))continue;const a=line.trim().split(/\s+/),n=Number(a[1]);if(n!==181||a.length<2+n+6)throw Error('scan');const range=a.slice(2,2+n).map(Number),[x,y,theta]=a.slice(2+n,5+n).map(Number);if(![x,y,theta,...range].every(Number.isFinite))throw Error('nonfinite');scans[count++]={x,y,theta,range};}
 const m=grid(JSON.stringify({map:scans}));if(JSON.stringify(m.summary)!==JSON.stringify(external.map))throw Error('map drift');const mapMs=clock()-pre;
 const l0=clock(),ds=landmarks(m).ds,k=16,landmarkMs=clock()-l0;
 const rankers=models.folds.map(f=>{let {A,B}=f.budgets.find(b=>b.k===k).model;return {name:'learned_'+f.train_site,predict:x=>A.reduce((s,a,j)=>s+B[j]*Math.tanh(a[12]+x.reduce((t,v,l)=>t+v*a[l],0)),0)};});
 const euclidean=(m,u,s,t)=>Math.hypot(u%m.w-t%m.w,Math.floor(u/m.w)-Math.floor(t/m.w))/Math.hypot(m.w,m.h);
 const coords=u=>[u%m.w+m.xmin,Math.floor(u/m.w)+m.ymin];
 const tasks=external.trials.map(row=>{let {s,t,cost:C}=row,gd=m.bfs(t).d;if(gd[s]!==C)throw Error('BFS drift');return {s,t,C,gd,row};});
 const methods=['classic','euclidean',...rankers.flatMap(r=>[r.name+'_lazy',r.name+'_gate'])];
 function decision(task){return gate.predict(features(coords(task.s),coords(task.t)));}
 function execute(task,name){let {s,t,C,gd}=task,q,active=false;
 if(name==='classic')q=search(m,s,t,k,'classic',null,ds,gd,C);
 else if(name==='euclidean')q=search(m,s,t,k,'cheap',euclidean,ds,gd,C);
 else {let r=rankers.find(r=>name===r.name+'_lazy'||name===r.name+'_gate');if(!r)throw Error('method');active=name.endsWith('_lazy')||decision(task)>gate.parameters.threshold;q=active?searchLazy(m,s,t,k,ds,r.predict,C):search(m,s,t,k,'cheap',euclidean,ds,gd,C);}
 const expected=name.endsWith('_gate')?(active?name.replace(/_gate$/,'_lazy'):'euclidean'):name;
 if(q.cost!==C||!q.path_valid||q.expanded!==task.row.methods[expected].expanded)throw Error('replay drift '+name);
 return {expanded:q.expanded,calls:q.calls??q.neural_calls??0,active,cost:q.cost};}
 const rows=tasks.map(task=>({s:task.s,t:task.t,cost:task.C,predicted_saving:decision(task),methods:Object.fromEntries(methods.map(name=>[name,execute(task,name)]))}));
 const total=name=>rows.reduce((s,r)=>s+r.methods[name].expanded,0),base=total('euclidean');
 const summary=methods.map(name=>({name,mean:total(name)/rows.length,saving_vs_euclidean_pct:100*(1-total(name)/base),calls:rows.reduce((s,r)=>s+r.methods[name].calls,0),active_queries:rows.filter(r=>r.methods[name].active).length,wins:rows.filter(r=>r.methods[name].expanded<r.methods.euclidean.expanded).length,losses:rows.filter(r=>r.methods[name].expanded>r.methods.euclidean.expanded).length}));
 const result={status:'executed_exploratory_query_gate',training_sites:development.folds.map(f=>f.site),test_site:external.site,parameters:gate.parameters,queries:rows.length,searches:rows.length*methods.length,summary,rows,limitations:'Exposed Örebro pilot, gate specification post hoc, not prospective; no tuning on Örebro labels in fit. Geometry-only gate; training target is expansions rather than latency. BFS labels used only for validation. No physical or generalization claim.'};
 if(withTiming){let seed=20261214;const rand=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};function batch(name){let checksum=0;for(let task of tasks)checksum+=execute(task,name).expanded;if(checksum!==total(name))throw Error('timing checksum');return checksum;}
 for(const name of methods)batch(name);
 const runs=[];for(let round=0;round<5;round++){const order=[...methods];for(let j=order.length-1;j>0;j--){let i=Math.floor(rand()*(j+1));[order[i],order[j]]=[order[j],order[i]];}const times={};for(const name of order){const start=clock();batch(name);times[name]=clock()-start;if(!(times[name]>0))throw Error('timer resolution');}runs.push({order,times});}
 result.timing={map_ms:mapMs,landmark_ms:landmarkMs,rounds:5,warmup_batches:methods.length,runs,summary:methods.map(name=>{const a=runs.map(r=>r.times[name]).sort((a,b)=>a-b);return {name,median_batch_ms:a[2],median_ms_per_query:a[2]/tasks.length,range_batch_ms:[a[0],a[4]]};}),scope:'Exploratory randomized warm wall-clock, validation included, map and landmark setup separate. Unknown isolated runtime hardware unless CLI supplies metadata; not CPU time, memory, cold-start or production latency.'};}
 return result;
}

const args=process.argv.slice(2),timing=args.includes('--timing'),files=args.filter(a=>a!=='--timing');
if(files.length!==4)throw Error('usage: node eval_orebro_query_gate.mjs <raw.log> <models.json> <development.json> <external.json> [--timing]');
const pins=["377161a5cec7cdb59786646d859eb4b49c02c2fa","6f051306ca4e94a9c46a889685f1e8d48b96fa52","c130ae91acf0b05cac16f9b3503d609308001a76","a9a1afba6142cc13318b95f770ac31ddde5309d4"];
function readPinned(file,sha){let b=fs.readFileSync(file);if(crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')!==sha)throw Error('blob mismatch: '+file);return b.toString('utf8');}
const [raw,models,development,external]=files.map((f,i)=>readPinned(f,pins[i]));
const result=run(raw,JSON.parse(models),JSON.parse(development),JSON.parse(external),core,()=>performance.now(),timing);
if(timing)result.environment={node:process.version,platform:process.platform,arch:process.arch,cpu:os.cpus()[0]?.model,logical_cpus:os.cpus().length,memory_bytes:os.totalmem()};
console.log(JSON.stringify(result,null,2));
