import fs from 'node:fs';
import crypto from 'node:crypto';
import * as core from './plateau_search_core.mjs';
import {createPlanner} from '../code/optimal_grid_planner.mjs';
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



function generator(seed){return ()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};}

function candidates(k,count,rng,extra=[]){
 const set=new Map(),add=a=>{a=[...a].sort((a,b)=>a-b);if(a.length!==k||new Set(a).size!==k||a.some(i=>i<0||i>=16))throw Error("subset");set.set(a.join(","),a);};
 add(Array.from({length:k},(_,i)=>i));for(const a of extra)add(a);
 while(set.size<count){let a=Array.from({length:16},(_,i)=>i);for(let i=0;i<k;i++){let j=i+Math.floor(rng()*(16-i));[a[i],a[j]]=[a[j],a[i]];}add(a.slice(0,k));}
 return [...set.values()];
}

function distances(m,ids){return ids.map(u=>{const d=m.bfs(u).d;return ids.map(v=>d[v]);});}

function tokens(F,D,S){
 const maxD=Math.max(1,...D.flat());
 return S.map(i=>{
 const others=S.filter(j=>j!==i),sep=others.map(j=>D[i][j]/maxD);
 const gain=F[i][0]-Math.max(...others.map(j=>F[j][0]));
 return [...F[i],Math.min(...sep),sep.reduce((a,b)=>a+b,0)/sep.length,gain,S.length/16];
 });
}

function forward(model,X){
 const {A,B,a,att}=model,D=a.length,H=A.length;
 const l=X.map(x=>att?x.reduce((s,v,j)=>s+v*a[j],0):0),max=Math.max(...l),w=l.map(v=>Math.exp(v-max)),sum=w.reduce((s,v)=>s+v,0);for(let i=0;i<w.length;i++)w[i]/=sum;
 const z=Array.from({length:D},(_,j)=>X.reduce((s,x,i)=>s+w[i]*x[j],0));
 const h=A.map(row=>Math.tanh(row[D]+z.reduce((s,v,j)=>s+v*row[j],0)));
 return {w,z,h,p:B[H]+h.reduce((s,v,i)=>s+v*B[i],0)};
}

function normalize(model,X){return X.map(x=>x.map((v,j)=>(v-model.mean[j])/model.scale[j]));}


function optimize(pool,order,budget,evaluate){
 if(!Number.isInteger(budget)||budget<1||budget>pool.length||order.length!==pool.length||new Set(order).size!==pool.length||order.some(i=>!Number.isInteger(i)||i<0||i>=pool.length))throw Error("invalid budget/order");
 let best=null,work=0,calls=0;
 for(const i of order.slice(0,budget)){
  const q=evaluate(i);if(!Number.isFinite(q.expanded)||q.calls<1)throw Error("invalid objective");
  work+=q.expanded;calls+=q.calls;
  if(best===null||q.expanded<best.expanded||(q.expanded===best.expanded&&i<best.index))best={index:i,expanded:q.expanded};
 }
 return {...best,work,calls,evaluated:order.slice(0,budget)};
}

function experiment(raw,prior,createPlanner,lib){
 const {reconstruct,generator,candidates,distances,tokens,forward,normalize}=lib;
 const eq=(x,y)=>{if(JSON.stringify(x)!==JSON.stringify(y))throw Error("identity mismatch");};
 function valid(m,s,t,d,q){if(q.status!=="found"||q.cost!==d||q.path.length!==d+1||q.path[0]!==s||q.path.at(-1)!==t||q.path.some((v,i)=>!m.g[v]||(i&&!m.nb(q.path[i-1]).includes(v))))throw Error("bad path");}
 const sites=[];let calibrationChecks=0,testChecks=0;
 for(let i=0;i<2;i++){
  const m=reconstruct(raw[i],i?"orebro":"mit"),ref=prior.sites[i];eq(m.summary,ref.map);
  const full=createPlanner(m.w,m.h,m.g,{landmarkStorage:"adaptive"}),ids=full.landmarkIds,D=distances(m,ids);
  if(ids.length!==16||new Set(full.metadata.landmarkWidths).size!==1)throw Error("unequal table widths");
  const forbidden=new Set(ref.rows.flatMap(q=>[q.s,q.t]));
  const cal=ref.calibration.map(q=>{if(forbidden.has(q.s)||forbidden.has(q.t))throw Error("leak");const exact=m.bfs(q.t).d[q.s];eq(exact,q.cost);return {...q,F:full.landmarkFeatures(q.s,q.t)};});
  const groups=[];
  for(const k of [4,8]){
   const rng=generator(20261230+100*i+k),pool=candidates(k,32,rng),scores=pool.map(S=>{
    let mean=0,attention=0,gap=0;
    for(const q of cal){const X=tokens(q.F,D,S);
     for(const name of ["mean","attention"]){const pred=prior.training.models[name].reduce((s,w)=>s+forward(w,normalize(w,X)).p/prior.training.models[name].length,0);if(name==="mean")mean+=pred;else attention+=pred;}
     gap+=Math.max(...S.map(j=>q.F[j][0]));
    }
    return {mean,attention,gap};
   });
   const all=pool.map((_,j)=>j),order={mean:[...all].sort((a,b)=>scores[a].mean-scores[b].mean||a-b),attention:[...all].sort((a,b)=>scores[a].attention-scores[b].attention||a-b),gap:[...all].sort((a,b)=>scores[b].gap-scores[a].gap||a-b)};
   const rank=(a)=>Object.fromEntries(a.map((j,z)=>[j,z]));
   const ar=rank(order.attention),gr=rank(order.gap);order.fusion=[...all].sort((a,b)=>ar[a]+gr[a]-ar[b]-gr[b]||a-b);
   for(let z=0;z<3;z++){const random=generator(83000+100*i+10*k+z),a=[...all];for(let j=a.length-1;j>0;j--){const t=Math.floor(random()*(j+1));[a[j],a[t]]=[a[t],a[j]];}order["random"+z]=a;}
   const cache=new Map();
   const evaluate=j=>{if(!cache.has(j)){let expanded=0;for(const q of cal){const a=full.plan(q.s,q.t,{mode:"euclidean",landmarkIndices:pool[j]});valid(m,q.s,q.t,q.cost,a);calibrationChecks++;expanded+=a.expanded;}cache.set(j,{expanded,calls:cal.length});}return cache.get(j);};
   const runs={};
   for(const b of [4,8])for(const [name,o] of Object.entries(order))runs[name+b]=optimize(pool,o,b,evaluate);
   runs.full=optimize(pool,all,all.length,evaluate);
   const finalists=[...new Set(Object.values(runs).map(x=>x.index))],tests=new Map();
   for(const j of finalists){
    const chosen=pool[j].map(z=>ids[z]),pl=createPlanner(m.w,m.h,m.g,{landmarkStorage:"adaptive",landmarkCells:chosen});
    if(pl.metadata.landmarkBytes!==full.metadata.landmarkBytes*k/16)throw Error("budget mismatch");
    const rows=[];
    for(const q of ref.rows){const exact=m.bfs(q.t).d[q.s];eq(exact,q.cost);const a=pl.plan(q.s,q.t,{mode:"euclidean"});valid(m,q.s,q.t,exact,a);testChecks++;rows.push(a.expanded);}
    tests.set(j,{rows,bytes:pl.metadata.landmarkBytes,landmark_cells:chosen});
   }
   for(const q of Object.values(runs)){const test=tests.get(q.index);q.mean_test_expansions=test.rows.reduce((a,b)=>a+b,0)/test.rows.length;q.calibration_regret_pct=100*(q.expanded/runs.full.expanded-1);q.table_bytes=test.bytes;}
   const random={};for(const b of [4,8]){const rows=[0,1,2].map(j=>runs["random"+j+b]);random[b]={mean_test_expansions:rows.reduce((s,q)=>s+q.mean_test_expansions,0)/3,mean_calibration_regret_pct:rows.reduce((s,q)=>s+q.calibration_regret_pct,0)/3};}
   groups.push({k,pool,scores,order,candidateCalibration:all.map(j=>cache.get(j)),runs,random,finalists:Object.fromEntries(tests),testQueries:ref.rows.map(q=>({s:q.s,t:q.t,cost:q.cost}))});
  }
  sites.push({site:ref.site,map:m.summary,calibration:ref.calibration,groups});
 }
 return {status:"executed_isolated_js",calibrationChecks,testChecks,sites,limitations:"Frozen attention/mean models from #347, no new training. Fresh seeded 32-subset pools include FPS prefix; same previously exposed maps and calibration/test queries. Shared evaluation cache avoids duplicate actual computations across simulated independent methods; per-method calls/work count standalone replay, not elapsed time. Full comparator is exhaustive only over sampled 32 candidates. No independent sites, physical trials, native timing or AAC reproduction. Matched retained table bytes; model and feature computation, candidate generation and preprocessing excluded from A* budget."};
}

function regression(){
 const pool=[[0],[1],[2],[3]],values=[8,2,2,1],visited=[];
 const a=optimize(pool,[2,1,3,0],2,i=>{visited.push(i);return {expanded:values[i],calls:3};});
 if(a.index!==1||a.calls!==6||a.work!==4||JSON.stringify(visited)!=="[2,1]")throw Error("budget/tie regression");
 let rejected=false;try{optimize(pool,[0,0,1,2],2,()=>({expanded:1,calls:1}));}catch{rejected=true;}if(!rejected)throw Error("duplicate order");
 return {budget:true,tie:true,invalidOrder:true};
}
const pins=["e6dc6aaceb44eaca7b628e59cfff9646ef15205b","377161a5cec7cdb59786646d859eb4b49c02c2fa","8f488b09d9f085f5b53f1dc228e207f271a547c5"];
const args=process.argv.slice(2);if(args.length===1&&args[0]==='--self-test'){console.log(JSON.stringify(regression(),null,2));}else{
if(args.length!==3)throw Error('usage: node eval_ngco.mjs mit.log orebro.log attention_subset_budget.json');
const data=args.map((file,i)=>{const b=fs.readFileSync(file);if(crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')!==pins[i])throw Error('blob mismatch '+i);return b.toString('utf8');});
const report=experiment(data.slice(0,2),JSON.parse(data[2]),createPlanner,{reconstruct,generator,candidates,distances,tokens,forward,normalize});report.regression=regression();console.log(JSON.stringify(report,null,2));}
