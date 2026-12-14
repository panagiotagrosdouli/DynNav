import {createPlanner} from '../code/optimal_grid_planner.mjs';
import {makeGridBranchBounds,selectGlobal,indices,popcount,choose} from '../code/global_certified_landmarks.mjs';
import {rng,mean,landmarkInputs,fitRanker} from '../code/learned_global_order.mjs';
import {branchFeatures,branchPolicy} from '../code/adaptive_branch_policy.mjs';
import {pathToFileURL} from 'node:url';
function runAdaptiveStudy(createPlanner,makeGridBranchBounds,selectGlobal,indices,popcount,choose,{small=false}={}){
 function fixture(seed,n,k){
  const rand=rng(seed),w=11,h=10,g=Array.from({length:w*h},(_,i)=>+(i<w||i%w===0||rand()>.24));
  // Alternating wall gaps create detours; top/left boundary retains a connected backbone.
  for(let x=3;x<w-1;x+=3){const gap=1+Math.floor(rand()*(h-2));for(let y=1;y<h;y++)if(y!==gap&&rand()<.8)g[y*w+x]=0;g[gap*w+x]=1;}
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
  return {seed,n,k,b,X,evaluate};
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

 const training=[],trainSeeds=[];
 function trainTree(f,e){
  const n=f.n,k=f.k,b=f.b,base=b.costs.reduce((x,y)=>x+y+1,0),sum=m=>b.costs.reduce((s,_,q)=>s+b.lowerBound(m,q),0);
  function visit(mask,remaining,need,rows){
   if(need===0)remaining=0;else if(need===popcount(remaining)){mask|=remaining;remaining=0;need=0;}
   const minMask=mask|indices(remaining).slice(0,need).reduce((m,i)=>m|(1<<i),0);
   const a={mask,remaining,need,minMask,count:choose(popcount(remaining),need),lb:sum(mask|remaining)};
   if(rows.length!==a.count)throw Error('partition count');
   const target=Math.min(...rows.map(r=>r.J))/base;
   training.push({site:f.seed,x:branchFeatures(a,f.X,b,k),y:target-1});
   if(remaining){
    const bit=remaining&-remaining,rest=remaining^bit;
    if(need<=popcount(rest))visit(mask,rest,need,rows.filter(r=>!(r.mask&bit)));
    if(need>0)visit(mask|bit,rest,need-1,rows.filter(r=>r.mask&bit));
   }
  }
  visit(0,(1<<n)-1,k,e.all);
 }
 const trainCount=small?3:20;
 for(let i=0;i<trainCount;i++){const f=fixture(124001+i*31,8,i%2?3:4);trainSeeds.push(f.seed);trainTree(f,exhaustive(f));}
 const models=(small?[1841]:[1841,1842,1843]).map(seed=>fitRanker(training,10,seed,100));
 const specs=small?[[8,3],[8,4]]:[...Array.from({length:10},(_,i)=>[i<4?8:10,i<4?(i%2?3:4):(i%2?4:5)]),[16,4],[16,8]];
 const tests=[],budgets=[100,500];let exactChecks=0,budgetChecks=0;
 for(let i=0;i<specs.length;i++){
  const [n,k]=specs[i],f=fixture(151001+i*37,n,k);if(trainSeeds.includes(f.seed))throw Error('training overlap');
  const e=exhaustive(f),runs={};
  for(const name of ['original','tie_only','min_mask','lower_bound','greedy_completion','learned']){
   function execute(expansionBudget){
    const policy=['original','tie_only'].includes(name)?null:branchPolicy(name,f.X,f.b,k,models);
    const r=selectGlobal({n,k,costs:f.b.costs,lowerBound:f.b.lowerBound,evaluate:f.evaluate,expansionBudget,tiePruning:name!=='original',branchPriority:policy?.score??null});
    if(r.work>expansionBudget||r.globalLowerBound>e.win.J||r.best&&r.best.objective<e.win.J||r.certified&&(r.best.mask!==e.win.mask||r.best.objective!==e.win.J)||r.work>e.work)throw Error('invalid certificate');
    return {...r,policyOverhead:policy?.stats()??{featureCalls:0,modelCalls:0,cachedBranches:0}};
   }
   const r=execute(Infinity);if(!r.certified||r.globalLowerBound!==e.win.J)throw Error('incomplete exact run');exactChecks++;
   runs[name]={...r,anytime:budgets.map(budget=>{budgetChecks++;return {budget,...execute(budget)};})};
  }
  tests.push({seed:f.seed,n,k,full:{objective:e.win.J,mask:e.win.mask,calls:e.calls,work:e.work,candidates:e.all.length},runs,preprocessing:f.b.stats});
 }
 const methods=Object.keys(tests[0].runs),summary={};
 for(const m of methods)summary[m]={work:tests.reduce((s,t)=>s+t.runs[m].work,0),calls:tests.reduce((s,t)=>s+t.runs[m].calls,0),visited:tests.reduce((s,t)=>s+t.runs[m].visitedBranchNodes,0),tiePruned:tests.reduce((s,t)=>s+t.runs[m].tiePrunedCandidates,0),featureCalls:tests.reduce((s,t)=>s+t.runs[m].policyOverhead.featureCalls,0),modelCalls:tests.reduce((s,t)=>s+t.runs[m].policyOverhead.modelCalls,0),bestOrTied:tests.filter(t=>t.runs[m].work===Math.min(...methods.map(a=>t.runs[a].work))).length,budgets:budgets.map((budget,j)=>({budget,certified:tests.filter(t=>t.runs[m].anytime[j].certified).length,incumbent:tests.filter(t=>t.runs[m].anytime[j].best!==null).length,meanRegretWithIncumbent:(()=>{const v=tests.filter(t=>t.runs[m].anytime[j].best!==null).map(t=>(t.runs[m].anytime[j].best.objective-t.full.objective)/t.full.objective);return v.length?mean(v):null;})()}))};
 return {status:'synthetic_adaptive_branch_study',small,trainCount,trainingRows:training.length,trainSeeds,models,tests,summary,exactChecks,budgetChecks,exhaustiveWork:tests.reduce((s,t)=>s+t.full.work,0),exhaustiveCalls:tests.reduce((s,t)=>s+t.full.calls,0)};
}
export function study(options={}){return runAdaptiveStudy(createPlanner,makeGridBranchBounds,selectGlobal,indices,popcount,choose,options);}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href)console.log(JSON.stringify(study({small:process.argv.includes('--small')}),null,2));
