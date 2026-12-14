import {createPlanner} from '../code/optimal_grid_planner.mjs';
import {makeGridBranchBounds,selectGlobal,indices,popcount,choose,makeRescueTable,makeBudgetedRescueTables} from '../code/global_certified_landmarks.mjs';
import {createBudgetedCertifiedPlanner} from '../code/budgeted_certified_planner.mjs';
import {rng,mean,landmarkInputs} from '../code/learned_global_order.mjs';
import {pathToFileURL} from 'node:url';
function runBudgetStudy(createPlanner,makeGridBranchBounds,selectGlobal,indices,popcount,choose,{small=false}={}){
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
  return {seed,n,k,b,X,evaluate,family,w,h,g,ids:pl.landmarkIds,queries};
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









 const specs=small?[[8,3,'walls'],[8,4,'rooms']]:[[8,3,'walls'],[8,4,'random'],[8,3,'rooms'],[8,4,'rooms'],[10,4,'walls'],[10,5,'random'],[10,4,'rooms'],[10,5,'rooms'],[16,4,'random'],[16,8,'rooms'],[8,4,'walls'],[10,3,'random']];
 let boundChecks=0,exactChecks=0,budgetChecks=0,routeChecks=0;const tests=[];
 for(let i=0;i<specs.length;i++){
  const [n,k,family]=specs[i],f=fixture(1091031+i*103,n,k,family),e=exhaustive(f),runs={},reference=f.b;
  const make=(cap)=>makeGridBranchBounds(f.w,f.h,f.g,f.ids,f.queries,{storage:'budgeted',sharedMaxBytes:cap,cacheEntries:64});
  const min=make(2**n*4*3+1536).storageStats().shared.minimumBytes;
  const caps={minimum:min,moderate:min+512,roomy:2**n*4*3+1536};
  for(const [name,cap] of Object.entries(caps)){
   const t=make(cap);
   for(let m=0;m<2**n;m++)for(let q=0;q<t.costs.length;q++){if(t.lowerBound(m,q)!==reference.lowerBound(m,q))throw Error('bound mismatch');boundChecks++;}
   if(t.storageStats().shared.peakTypedBytes>cap)throw Error('shared cap');
   const r=createBudgetedCertifiedPlanner(f.w,f.h,f.g,f.queries,{landmarkCount:n,subsetSize:k,sharedMaxBytes:cap});
   if(!r.selection.certified||r.fallback||r.selection.best.mask!==e.win.mask||r.selection.best.objective!==e.win.J||r.storageStats().shared.peakTypedBytes>cap)throw Error('certificate mismatch');exactChecks++;
   for(const budget of [0,100,500]){
    const b=createBudgetedCertifiedPlanner(f.w,f.h,f.g,f.queries,{landmarkCount:n,subsetSize:k,sharedMaxBytes:cap,expansionBudget:budget});
    if(b.selection.work>budget||b.selection.globalLowerBound>e.win.J||b.selection.certified&&b.selection.best.mask!==e.win.mask||b.fallback===b.selection.certified||b.storageStats().shared.peakTypedBytes>cap)throw Error('budget mismatch');budgetChecks++;
    // Fresh endpoint pairs, independently checked by BFS, no calibration label access in planning.
    const forbidden=new Set(f.queries.flatMap(q=>[q.s,q.t]));
    const cells=f.g.map((v,j)=>v&&!forbidden.has(j)?j:-1).filter(j=>j>=0),nb=u=>[u%f.w?u-1:-1,u%f.w<f.w-1?u+1:-1,u>=f.w?u-f.w:-1,u+f.w<f.g.length?u+f.w:-1].filter(v=>v>=0&&f.g[v]);
    for(let j=0;j<Math.min(5,cells.length);j++){
     const s=cells[j],t=cells[cells.length-1-j],d=Array(f.g.length).fill(-1),q=[s];d[s]=0;for(let l=0;l<q.length;l++)for(const v of nb(q[l]))if(d[v]<0){d[v]=d[q[l]]+1;q.push(v);}
     const a=b.plan(s,t);
     if(d[t]<0?a.status!=='unreachable':a.status!=='found'||a.cost!==d[t]||a.path.length!==d[t]+1||a.path[0]!==s||a.path.at(-1)!==t||a.path.some((v,i)=>!f.g[v]||i&&!nb(a.path[i-1]).includes(v)))throw Error('route mismatch');routeChecks++;
    }
   }
   runs[name]={cap,work:r.selection.work,calls:r.selection.calls,mask:r.selection.best.mask,storage:r.storageStats(),landmarkBytes:r.landmarkBytes};
  }
  if(min>0){let denied=false;try{make(min-1)}catch(e){if(!String(e).includes('infeasible'))throw e;denied=true;}if(!denied)throw Error('infeasible accepted');}
  tests.push({seed:f.seed,n,k,family,min,runs});
 }
 const hist=new Map([[0,100],[3,40],[7,10]]),records=Array.from({length:3},()=>({hist,pathFloor:1})),components=[];
 for(const cap of [27,283,795]){
  const b=makeBudgetedRescueTables(8,records,cap,0),ref=makeRescueTable(8,hist,1);
  for(let i=0;i<1000;i++)for(const t of b.tables){if(t.get(i%256)!==ref.get(i%256))throw Error('shared transition mismatch');boundChecks++;}
  const s=b.snapshot();if(s.peakTypedBytes>cap||b.tables.reduce((s,t)=>s+t.stats.promotions,0)!==(cap===27?0:cap===283?1:3))throw Error('promotion budget mismatch');
  components.push({cap,...s,queries:b.tables.map(t=>({...t.stats}))});
 }
 return {status:'synthetic_shared_budget_planner',tests,components,boundChecks,exactChecks,budgetChecks,routeChecks};
}
export function study(options={}){return runBudgetStudy(createPlanner,makeGridBranchBounds,selectGlobal,indices,popcount,choose,options);}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href)console.log(JSON.stringify(study({small:process.argv.includes('--small')}),null,2));
