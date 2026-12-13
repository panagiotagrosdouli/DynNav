import {createPlanner} from '../code/optimal_grid_planner.mjs';
import {makeGridBranchBounds,selectGlobal,indices,popcount,choose} from '../code/global_certified_landmarks.mjs';
import {rng,mean,landmarkInputs,fitRanker} from '../code/learned_global_order.mjs';
import {hybridFeatures,hybridExecute,hybridScore,hybridDecision} from '../code/hybrid_certified_policy.mjs';
import {pathToFileURL} from 'node:url';
function runHybridStudy(createPlanner,makeGridBranchBounds,selectGlobal,indices,popcount,choose,{small=false}={}){
 function fixture(seed,n,k,family){
  const rand=rng(seed),w=11,h=10,g=Array.from({length:w*h},(_,i)=>+(i<w||i%w===0||rand()>.24));
  // Alternating wall gaps create detours; top/left boundary retains a connected backbone.
  if(family==='walls')for(let x=3;x<w-1;x+=3){const gap=1+Math.floor(rand()*(h-2));for(let y=1;y<h;y++)if(y!==gap&&rand()<.8)g[y*w+x]=0;g[gap*w+x]=1;}
  if(family==='rooms'){for(const x of [3,7]){const gap=1+Math.floor(rand()*(h-2));for(let y=1;y<h;y++)g[y*w+x]=+(y===gap);}for(const y of [4,7]){const gap=1+Math.floor(rand()*(w-2));for(let x=1;x<w;x++)if(x!==3&&x!==7)g[y*w+x]=+(x===gap);}}
  const nb=u=>[u%w?u-1:-1,u%w<w-1?u+1:-1,u>=w?u-w:-1,u+w<g.length?u+w:-1].filter(v=>v>=0&&g[v]);
  function bfs(s){const d=Array(g.length).fill(-1),q=[s];d[s]=0;for(let i=0;i<q.length;i++)for(const v of nb(q[i]))if(d[v]<0){d[v]=d[q[i]]+1;q.push(v);}return {d,q};}
  const pl=createPlanner(w,h,g,{landmarkCount:n,landmarkStorage:'adaptive'});if(pl.landmarkIds.length!==n)throw Error('small fixture component');
  const component=bfs(pl.landmarkIds[0]).q,candidates=[],seen=new Set();
  for(let i=0;i<50;i++){
   const s=component[Math.floor(rand()*component.length)],t=component[Math.floor(rand()*component.length)],key=s+':'+t;
   if(s===t||seen.has(key))continue;seen.add(key);
   const d=bfs(s).d[t],man=Math.abs(s%w-t%w)+Math.abs(Math.floor(s/w)-Math.floor(t/w));
   candidates.push({s,t,d,detour:d-man});
  }
  const queries=candidates.sort((a,b)=>b.detour-a.detour||b.d-a.d||a.s-b.s||a.t-b.t).slice(0,3).map(({s,t})=>({s,t}));
  if(queries.length!==3)throw Error('missing queries');
  const b=makeGridBranchBounds(w,h,g,pl.landmarkIds,queries),X=landmarkInputs(pl,b,queries,k);
  function evaluate(mask,q,limit){
   const {s,t}=queries[q],r=pl.plan(s,t,{mode:'euclidean',landmarkIndices:indices(mask),expansionLimit:limit});
   if(r.status==='found'&&(r.cost!==b.costs[q]||r.path.length!==r.cost+1||r.path[0]!==s||r.path.at(-1)!==t||r.path.some((v,i)=>!g[v]||i&&!nb(r.path[i-1]).includes(v))))throw Error('invalid route');
   return r;
  }
  return {seed,n,k,b,X,evaluate,family};
 }
 function exhaustive(f){
  const {n,k,b,evaluate}=f,all=[];
  for(let m=0;m<(1<<n);m++)if(popcount(m)===k){
   let J=0;
   for(let q=0;q<b.costs.length;q++){const r=evaluate(m,q,Infinity);if(r.status!=='found'||r.expanded<b.lowerBound(m,q))throw Error('invalid exhaustive run');J+=r.expanded;}
   all.push({mask:m,J});
  }
  if(all.length!==choose(n,k))throw Error('missing candidates');
  const win=all.reduce((a,b)=>b.J<a.J||b.J===a.J&&b.mask<a.mask?b:a);
  return {all,win,work:all.reduce((s,r)=>s+r.J,0),calls:all.length*b.costs.length};
 }





 const alternatives=['index','gap','bound_greedy','reverse'],baseName='greedy_completion',trainCount=small?6:40,calCount=small?3:16;
 const train=[],cal=[],test=[];
 function paired(seed,n,k,family){
  const f=fixture(seed,n,k,family),x=hybridFeatures(f),runs={};
  for(const name of [baseName,...alternatives])runs[name]=hybridExecute(f,selectGlobal,name);
  const base=runs[baseName];if(!base.certified||base.work<=0||Object.values(runs).some(r=>!r.certified||r.best.mask!==base.best.mask||r.best.objective!==base.best.objective))throw Error('paired certificate');
  const gains=Object.fromEntries(alternatives.map(name=>[name,(base.work-runs[name].work)/base.work]));
  return {f,x,runs,gains};
 }
 for(let i=0;i<trainCount;i++)train.push(paired(581003+i*71,i%3===0?10:8,i%2?3:4,i%2?'random':'walls'));
 for(let i=0;i<calCount;i++)cal.push(paired(631007+i*73,i%3===0?10:8,i%2?3:4,i%2?'random':'walls'));
 const seeds=small?[6511]:[6511,6512,6513],models=Object.fromEntries(alternatives.map(name=>[name,seeds.map(seed=>fitRanker(train.map(r=>({x:r.x,y:r.gains[name]})),8,seed,small?30:120))]));
 // One-sided empirical residual envelope across all alternatives and calibration maps.
 const residuals=cal.flatMap(r=>hybridScore(models,r.x).map(s=>({seed:r.f.seed,name:s.name,overestimate:s.low-r.gains[s.name]})));
 const margin=Math.max(0,...residuals.map(r=>r.overestimate));
 const specs=small?[[8,3,'walls'],[8,4,'rooms']]:[[8,3,'walls'],[8,4,'random'],[8,3,'rooms'],[8,4,'rooms'],[10,4,'walls'],[10,5,'random'],[10,4,'rooms'],[10,5,'rooms'],[16,4,'random'],[16,8,'rooms'],[8,4,'walls'],[10,3,'random']];
 const budgets=[0,100,500];let exactChecks=0,budgetChecks=0;
 for(let i=0;i<specs.length;i++){
  const [n,k,family]=specs[i],r=paired(691009+i*79,n,k,family),f=r.f,e=exhaustive(f),runs={};
  if([...train,...cal].some(t=>t.f.seed===f.seed))throw Error('seed overlap');
  const ungated=hybridDecision(models,r.x,margin,{gated:false}),gated=hybridDecision(models,r.x,margin),oracle=Object.keys(r.runs).sort((a,b)=>r.runs[a].work-r.runs[b].work||a.localeCompare(b))[0];
  const choices={...Object.fromEntries([baseName,...alternatives].map(name=>[name,name])),ungated:ungated.selected,gated:gated.selected,oracle};
  function audit(v,budget){if(v.work>budget||v.globalLowerBound>e.win.J||v.best&&v.best.objective<e.win.J||v.certified&&(v.best.mask!==e.win.mask||v.best.objective!==e.win.J)||v.work>e.work)throw Error('invalid certificate');}
  for(const [name,selected] of Object.entries(choices)){
   const v=r.runs[selected];audit(v,Infinity);if(!v.certified||v.globalLowerBound!==e.win.J)throw Error('incomplete exact run');exactChecks++;
   runs[name]={selected,...v,anytime:budgets.map(budget=>{const q=hybridExecute(f,selectGlobal,selected,budget);audit(q,budget);budgetChecks++;return {budget,...q};})};
  }
  test.push({seed:f.seed,n,k,family,features:r.x,gains:r.gains,decisions:{ungated,gated,oracle},full:{objective:e.win.J,mask:e.win.mask,calls:e.calls,work:e.work,candidates:e.all.length},runs,preprocessing:f.b.stats});
 }
 const methods=Object.keys(test[0].runs),summary={};
 for(const m of methods){const rows=test.map(t=>t.runs[m]);summary[m]={work:rows.reduce((s,r)=>s+r.work,0),calls:rows.reduce((s,r)=>s+r.calls,0),visited:rows.reduce((s,r)=>s+r.visitedBranchNodes,0),switched:test.filter(t=>t.runs[m].selected!==baseName).length,better:test.filter(t=>t.runs[m].work<t.runs[baseName].work).length,worse:test.filter(t=>t.runs[m].work>t.runs[baseName].work).length,equal:test.filter(t=>t.runs[m].work===t.runs[baseName].work).length,bestOrTied:test.filter(t=>t.runs[m].work===t.runs.oracle.work).length,budgets:budgets.map((budget,j)=>({budget,certified:test.filter(t=>t.runs[m].anytime[j].certified).length,incumbent:test.filter(t=>t.runs[m].anytime[j].best!==null).length}))};}
 const compact=r=>({seed:r.f.seed,n:r.f.n,k:r.f.k,family:r.f.family,features:r.x,gains:r.gains,work:Object.fromEntries(Object.entries(r.runs).map(([m,v])=>[m,v.work]))});
 return {status:'synthetic_hybrid_policy_selection',small,trainCount,calCount,models,margin,residuals,training:train.map(compact),calibration:cal.map(compact),tests:test,summary,exactChecks,budgetChecks,exhaustiveWork:test.reduce((s,t)=>s+t.full.work,0),exhaustiveCalls:test.reduce((s,t)=>s+t.full.calls,0),trainingWork:train.reduce((s,t)=>s+Object.values(t.runs).reduce((v,r)=>v+r.work,0),0),calibrationWork:cal.reduce((s,t)=>s+Object.values(t.runs).reduce((v,r)=>v+r.work,0),0)};
}
export function study(options={}){return runHybridStudy(createPlanner,makeGridBranchBounds,selectGlobal,indices,popcount,choose,options);}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href)console.log(JSON.stringify(study({small:process.argv.includes('--small')}),null,2));
