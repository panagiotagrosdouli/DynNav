import {createPlanner} from '../code/optimal_grid_planner.mjs';
import {makeGridBranchBounds,selectGlobal,indices,popcount,choose,cardinalityLowerBound} from '../code/global_certified_landmarks.mjs';
import {rng,mean,landmarkInputs} from '../code/learned_global_order.mjs';
import {pathToFileURL} from 'node:url';
function runCardinalityStudy(createPlanner,makeGridBranchBounds,selectGlobal,indices,popcount,choose,{small=false}={}){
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






 const specs=small?[[8,3,'walls'],[8,4,'rooms']]:[[8,3,'walls'],[8,4,'random'],[8,3,'rooms'],[8,4,'rooms'],[10,4,'walls'],[10,5,'random'],[10,4,'rooms'],[10,5,'rooms'],[16,4,'random'],[16,8,'rooms'],[8,4,'walls'],[10,3,'random']];
 const tests=[],budgets=[0,100,500];let exactChecks=0,budgetChecks=0,branchAudits=0,strictAudits=0;
 for(let i=0;i<specs.length;i++){
  const [n,k,family]=specs[i],f=fixture(781013+i*83,n,k,family),e=exhaustive(f),runs={},allMask=(1<<n)-1;
  const random=rng(981013+i),sum=m=>f.b.costs.reduce((s,_,q)=>s+f.b.lowerBound(m,q),0);
  // Independently enumerate feasible descendants of random nonterminal states.
  for(let trial=0;trial<100;trial++){
   let mask=0,remaining=0;for(let j=0;j<n;j++){const v=Math.floor(random()*3);if(v===1)mask|=1<<j;else if(v===2)remaining|=1<<j;}
   const need=k-popcount(mask);if(need<=0||need>=popcount(remaining))continue;
   const floors=f.b.costs.map((_,q)=>f.b.lowerBound(mask|remaining,q)),lower=cardinalityLowerBound(mask,remaining,need,floors.length,f.b.lowerBound,floors),union=sum(mask|remaining);
   const descendants=e.all.filter(r=>(r.mask&mask)===mask&&(r.mask&~(mask|remaining))===0);
   if(descendants.length!==choose(popcount(remaining),need)||lower<union||descendants.some(r=>lower>sum(r.mask)||lower>r.J))throw Error('unsafe branch bound');
   branchAudits++;if(lower>union)strictAudits++;
  }
  for(const name of ['union_fixed','cardinality_fixed','union_strong','cardinality_strong','cardinality_strong_low']){
   function execute(expansionBudget){
    const r=selectGlobal({n,k,costs:f.b.costs,lowerBound:f.b.lowerBound,evaluate:f.evaluate,tiePruning:true,cardinalityBound:name.startsWith('cardinality'),splitStrategy:name.includes('strong')?'strong':'fixed',branchPriority:name.endsWith('_low')?a=>a.lb:null,expansionBudget});
    if(r.work>expansionBudget||r.globalLowerBound>e.win.J||r.best&&r.best.objective<e.win.J||r.certified&&(r.best.mask!==e.win.mask||r.best.objective!==e.win.J)||r.work>e.work)throw Error('invalid certificate');return r;
   }
   const r=execute(Infinity);if(!r.certified||r.globalLowerBound!==e.win.J)throw Error('incomplete exact run');exactChecks++;
   runs[name]={...r,anytime:budgets.map(budget=>{budgetChecks++;return {budget,...execute(budget)};})};
  }
  if(runs.cardinality_fixed.work!==runs.union_fixed.work||runs.cardinality_fixed.calls!==runs.union_fixed.calls||runs.cardinality_fixed.visitedBranchNodes>runs.union_fixed.visitedBranchNodes)throw Error('fixed traversal invariant');
  tests.push({seed:f.seed,n,k,family,full:{objective:e.win.J,mask:e.win.mask,calls:e.calls,work:e.work,candidates:e.all.length},runs,preprocessing:f.b.stats});
 }
 const methods=Object.keys(tests[0].runs),summary={};
 for(const m of methods){const rows=tests.map(t=>t.runs[m]),sum=key=>rows.reduce((s,r)=>s+r[key],0);summary[m]={work:sum('work'),calls:sum('calls'),visited:sum('visitedBranchNodes'),generated:sum('generatedNodes'),boundLookups:sum('boundLookups'),cardinalityCalls:sum('cardinalityCalls'),cardinalityRaised:sum('cardinalityRaised'),splitTrials:sum('splitTrials'),bestOrTied:tests.filter(t=>t.runs[m].work===Math.min(...methods.map(a=>t.runs[a].work))).length,budgets:budgets.map((budget,j)=>({budget,certified:tests.filter(t=>t.runs[m].anytime[j].certified).length,incumbent:tests.filter(t=>t.runs[m].anytime[j].best!==null).length}))};}
 return {status:'synthetic_cardinality_bound_study',small,tests,summary,exactChecks,budgetChecks,branchAudits,strictAudits,exhaustiveWork:tests.reduce((s,t)=>s+t.full.work,0),exhaustiveCalls:tests.reduce((s,t)=>s+t.full.calls,0)};
}
export function study(options={}){return runCardinalityStudy(createPlanner,makeGridBranchBounds,selectGlobal,indices,popcount,choose,options);}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href)console.log(JSON.stringify(study({small:process.argv.includes('--small')}),null,2));
