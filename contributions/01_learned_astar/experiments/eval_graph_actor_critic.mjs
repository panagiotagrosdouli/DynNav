import {createPlanner} from '../code/optimal_grid_planner.mjs';
import {makeGridBranchBounds,selectGlobal,indices,popcount,choose} from '../code/global_certified_landmarks.mjs';
import {rng,mean,landmarkInputs} from '../code/learned_global_order.mjs';
import {branchPolicy} from '../code/adaptive_branch_policy.mjs';
import {makeEpisodePolicy,costOf} from '../code/rl_branch_policy.mjs';
import {graphContext,trainGraph,graphEnsemble} from '../code/graph_actor_critic.mjs';
import {readFileSync} from 'node:fs';
import {pathToFileURL} from 'node:url';
function runGraphStudy(createPlanner,makeGridBranchBounds,selectGlobal,indices,popcount,choose,linearWeights,{small=false}={}){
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



 const trainCount=small?3:12,epochs=small?2:10,seeds=small?[4311]:[4311,4312],fixtures=[];
 const args=f=>({n:f.n,k:f.k,costs:f.b.costs,lowerBound:f.b.lowerBound,evaluate:f.evaluate,tiePruning:true});
 for(let i=0;i<trainCount;i++){const f=fixture(341003+i*53,8,i%2?3:4),reference=selectGlobal(args(f));if(!reference.certified)throw Error('training reference');fixtures.push({f,reference});}
 const graph=seeds.map(seed=>trainGraph(fixtures,selectGlobal,seed,epochs,true)),noedge=seeds.map(seed=>trainGraph(fixtures,selectGlobal,seed,epochs,false));
 const specs=small?[[8,3],[8,4]]:[...Array.from({length:8},(_,i)=>[i<4?8:10,i<4?(i%2?3:4):(i%2?4:5)]),[16,4],[16,8]];
 const tests=[],budgets=[100,500];let exactChecks=0,budgetChecks=0;
 for(let i=0;i<specs.length;i++){
  const [n,k]=specs[i],f=fixture(371009+i*59,n,k),e=exhaustive(f),runs={};
  if(fixtures.some(t=>t.f.seed===f.seed))throw Error('seed overlap');
  for(const name of ['index','lower_bound','greedy_completion','linear_rl','noedge_ac','graph_ac']){
   function execute(expansionBudget){
    const policy=['lower_bound','greedy_completion'].includes(name)?branchPolicy(name,f.X,f.b,k):null;
    const neural=name==='graph_ac'||name==='noedge_ac'?graphEnsemble((name==='graph_ac'?graph:noedge).map(m=>m.model),graphContext(f.X,f.b,k,name==='graph_ac')):null;
    const linear=name==='linear_rl'?makeEpisodePolicy(linearWeights,f.X,f.b,k):null;
    const r=selectGlobal({...args(f),expansionBudget,branchChoice:neural?.chooseChild??linear?.chooseChild??null,branchPriority:policy?.score??null});
    if(r.work>expansionBudget||r.globalLowerBound>e.win.J||r.best&&r.best.objective<e.win.J||r.certified&&(r.best.mask!==e.win.mask||r.best.objective!==e.win.J)||r.work>e.work)throw Error('invalid certificate');
    return {...r,proxyCost:costOf(r),policyOverhead:neural?.stats()??policy?.stats()??null};
   }
   const r=execute(Infinity);if(!r.certified||r.globalLowerBound!==e.win.J)throw Error('incomplete exact run');exactChecks++;
   runs[name]={...r,anytime:budgets.map(budget=>{budgetChecks++;return {budget,...execute(budget)};})};
  }
  tests.push({seed:f.seed,n,k,full:{objective:e.win.J,mask:e.win.mask,calls:e.calls,work:e.work,candidates:e.all.length},runs,preprocessing:f.b.stats});
 }
 const methods=Object.keys(tests[0].runs),summary={};
 for(const m of methods)summary[m]={work:tests.reduce((s,t)=>s+t.runs[m].work,0),calls:tests.reduce((s,t)=>s+t.runs[m].calls,0),visited:tests.reduce((s,t)=>s+t.runs[m].visitedBranchNodes,0),choiceCalls:tests.reduce((s,t)=>s+t.runs[m].choiceCalls,0),encoderCalls:tests.reduce((s,t)=>s+(t.runs[m].policyOverhead?.encoderCalls??0),0),include:tests.reduce((s,t)=>s+(t.runs[m].policyOverhead?.include??0),0),bestOrTied:tests.filter(t=>t.runs[m].work===Math.min(...methods.map(a=>t.runs[a].work))).length,budgets:budgets.map((budget,j)=>({budget,certified:tests.filter(t=>t.runs[m].anytime[j].certified).length,incumbent:tests.filter(t=>t.runs[m].anytime[j].best!==null).length,meanRegretWithIncumbent:(()=>{const v=tests.filter(t=>t.runs[m].anytime[j].best!==null).map(t=>(t.runs[m].anytime[j].best.objective-t.full.objective)/t.full.objective);return v.length?mean(v):null;})()}))};
 return {status:'synthetic_graph_actor_critic_study',small,trainCount,trainSeeds:fixtures.map(t=>t.f.seed),epochs,graph,noedge,linearWeights,tests,summary,exactChecks,budgetChecks,exhaustiveWork:tests.reduce((s,t)=>s+t.full.work,0),exhaustiveCalls:tests.reduce((s,t)=>s+t.full.calls,0)};
}
const weights=JSON.parse(readFileSync(new URL('../results/rl_branch_policy_synthetic_2026-12-13.json',import.meta.url),'utf8')).weights;
export function study(options={}){return runGraphStudy(createPlanner,makeGridBranchBounds,selectGlobal,indices,popcount,choose,weights,options);}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href)console.log(JSON.stringify(study({small:process.argv.includes('--small')}),null,2));
