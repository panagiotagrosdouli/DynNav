import {createPlanner} from '../code/optimal_grid_planner.mjs';
import {makeGridBranchBounds,selectGlobal,indices,popcount,choose,makeRescueTable,makeOnlineRescueTable} from '../code/global_certified_landmarks.mjs';
import {rng,mean,landmarkInputs} from '../code/learned_global_order.mjs';
import {pathToFileURL} from 'node:url';
function runOnlineStudy(createPlanner,makeGridBranchBounds,selectGlobal,indices,popcount,choose,{small=false}={}){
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
 const tests=[],budgets=[0,100,500];let boundChecks=0,exactChecks=0,budgetChecks=0;
 for(let i=0;i<specs.length;i++){
  const [n,k,family]=specs[i],f=fixture(991031+i*97,n,k,family),e=exhaustive(f),runs={},reference=f.b;
  function make(storage){return makeGridBranchBounds(f.w,f.h,f.g,f.ids,f.queries,{storage,cacheEntries:64,onlineMaxBytesPerQuery:storage==='online'?262144:Infinity});}
  const o=make('online');
  for(let m=0;m<(1<<n);m++)for(let q=0;q<o.costs.length;q++){if(o.lowerBound(m,q)!==reference.lowerBound(m,q))throw Error('lossy online bound');boundChecks++;}
  for(const mode of ['dense32','adaptive','sparse','auto','online']){
   function execute(expansionBudget){
    const t=make(mode),r=selectGlobal({n,k,costs:t.costs,lowerBound:t.lowerBound,evaluate:f.evaluate,tiePruning:true,expansionBudget});
    if(r.work>expansionBudget||r.globalLowerBound>e.win.J||r.best&&r.best.objective<e.win.J||r.certified&&(r.best.mask!==e.win.mask||r.best.objective!==e.win.J))throw Error('invalid certificate');
    const storage=t.storageStats();if(mode==='online'&&storage.queries.some(q=>q.peakTypedBytes>262144))throw Error('budget breach');
    return {r,storage,preprocessing:t.stats};
   }
   const v=execute(Infinity);if(!v.r.certified||v.r.globalLowerBound!==e.win.J)throw Error('incomplete exact run');exactChecks++;
   runs[mode]={...v,anytime:budgets.map(budget=>{budgetChecks++;return {budget,...execute(budget)};})};
   if(mode!=='dense32'&&(JSON.stringify(v.r)!==JSON.stringify(runs.dense32.r)||runs[mode].anytime.some((t,j)=>JSON.stringify(t.r)!==JSON.stringify(runs.dense32.anytime[j].r))))throw Error('backend behavioral mismatch');
  }
  tests.push({seed:f.seed,n,k,family,full:{objective:e.win.J,mask:e.win.mask,calls:e.calls,work:e.work,candidates:e.all.length},runs});
 }
 const summary={};for(const mode of Object.keys(tests[0].runs)){const rows=tests.map(t=>t.runs[mode]),qs=rows.flatMap(r=>r.storage.queries);summary[mode]={bytes:rows.reduce((s,r)=>s+r.storage.boundTableBytes,0),work:rows.reduce((s,r)=>s+r.r.work,0),calls:rows.reduce((s,r)=>s+r.r.calls,0),promotions:qs.reduce((s,q)=>s+(q.promotions??0),0),scanPairs:qs.reduce((s,q)=>s+(q.scannedPairs??0),0),zetaAdds:mode==='dense32'?rows.reduce((s,r)=>s+r.preprocessing.zetaAdds,0):qs.reduce((s,q)=>s+(q.zetaAdds??0),0)};}
 // Separate controlled component workloads: long/short streams, locality and tight cap.
 const components=[];let componentChecks=0;
 for(const [k,count,lookups,hot] of [[12,64,128,false],[12,64,4096,false],[12,64,4096,true],[12,512,4096,false],[16,128,8192,false],[16,2048,8192,false]]){
  const rand=rng(88173+k*101+count),h=new Map();while(h.size<count)h.set(Math.floor(rand()*2**k),1+Math.floor(rand()*30));
  const stream=Array.from({length:lookups},(_,i)=>hot?i%8:Math.floor(rand()*2**k)),reference=makeRescueTable(k,h,1,{storage:'adaptive'});
  const total=[...h.values()].reduce((s,v)=>s+v,0),width=total<=255?1:total<=65535?2:4,tight=count*(2+width)+64*8;
  const variants={sparse:makeRescueTable(k,h,1,{storage:'sparse'}),online:makeOnlineRescueTable(k,h,1),tight:makeOnlineRescueTable(k,h,1,{maxBytes:tight})};
  for(const m of stream){const v=reference.get(m);for(const t of Object.values(variants)){if(t.get(m)!==v)throw Error('component mismatch');componentChecks++;}}
  for(const [name,t] of Object.entries(variants))if(name==='tight'&&t.stats.peakTypedBytes>tight)throw Error('tight cap exceeded');
  components.push({k,count,lookups,hot,tightMaxBytes:tight,adaptive:{...reference.stats},...Object.fromEntries(Object.entries(variants).map(([m,t])=>[m,{...t.stats}]))});
 }
 return {status:'synthetic_online_storage_study',small,tests,summary,components,boundChecks,componentChecks,exactChecks,budgetChecks};
}
export function study(options={}){return runOnlineStudy(createPlanner,makeGridBranchBounds,selectGlobal,indices,popcount,choose,options);}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href)console.log(JSON.stringify(study({small:process.argv.includes('--small')}),null,2));
