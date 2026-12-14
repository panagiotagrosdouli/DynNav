import {createPlanner} from '../code/optimal_grid_planner.mjs';
import {makeGridBranchBounds,selectGlobal,indices,choose,popcount} from '../code/global_certified_landmarks.mjs';

function regression(createPlanner,makeGridBranchBounds,selectGlobal,indices,choose,popcount){
 let seed=81231;const rand=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};
 let grids=0,boundChecks=0,exactChecks=0,budgetChecks=0,fullWork=0,certifiedWork=0,fullCalls=0,certifiedCalls=0,branchPruned=0,leafPruned=0;
 for(let trial=0;trial<40;trial++){
  const w=9,h=8,g=Array.from({length:w*h},(_,i)=>+(i<w||i%w===0||rand()>.25));
  const pl=createPlanner(w,h,g,{landmarkCount:8,landmarkStorage:'adaptive'}),n=pl.landmarkIds.length,k=trial%2?3:4;
  if(n!==8)throw Error('fixture too small');
  const component=[];const seen=new Set([0]);component.push(0);
  for(let i=0;i<component.length;i++){const u=component[i];for(const v of [u%w?u-1:-1,u%w<w-1?u+1:-1,u>=w?u-w:-1,u+w<g.length?u+w:-1])if(v>=0&&g[v]&&!seen.has(v)){seen.add(v);component.push(v);}}
  const queries=Array.from({length:3},()=>({s:component[Math.floor(rand()*component.length)],t:component[Math.floor(rand()*component.length)]}));
  const b=makeGridBranchBounds(w,h,g,pl.landmarkIds,queries);
  const evaluate=(mask,q,limit)=>pl.plan(queries[q].s,queries[q].t,{mode:'euclidean',landmarkIndices:indices(mask),expansionLimit:limit});
  const totals=[];let work=0;
  for(let mask=0;mask<(1<<n);mask++){
   let J=0;
   for(let q=0;q<queries.length;q++){const r=evaluate(mask,q,Infinity);if(r.status!=='found'||r.cost!==b.costs[q]||r.expanded<b.lowerBound(mask,q)||r.path.length!==r.cost+1)throw Error('bound or planner mismatch');J+=r.expanded;boundChecks++;}
   if(popcount(mask)===k){totals.push({mask,J});work+=J;}
  }
  const win=totals.slice().sort((a,b)=>a.J-b.J||a.mask-b.mask)[0];
  const order=Array.from({length:n},(_,i)=>i).sort((a,b)=>a-b);
  const args={n,k,costs:b.costs,lowerBound:b.lowerBound,evaluate};
  for(const ord of [order,order.slice().reverse()]){
   const r=selectGlobal({...args,order:ord});
   if(!r.certified||r.best.mask!==win.mask||r.best.objective!==win.J||r.globalLowerBound!==win.J||r.work>work||r.totalCandidates!==choose(n,k))throw Error('global selection mismatch');
   exactChecks++;
   if(ord===order){fullWork+=work;certifiedWork+=r.work;fullCalls+=totals.length*queries.length;certifiedCalls+=r.calls;branchPruned+=r.branchPrunedCandidates;leafPruned+=r.leafPrunedCandidates;}
   for(const expansionBudget of [0,1,Math.floor(work/20),Math.floor(work/3),work]){
    const x=selectGlobal({...args,order:ord,expansionBudget});
    if(x.work>expansionBudget||x.globalLowerBound>win.J||x.best&&x.best.objective<win.J||x.certified&&(x.best.mask!==win.mask||x.best.objective!==win.J)||expansionBudget===work&&!x.certified)throw Error('budget certificate mismatch');
    budgetChecks++;
   }
  }
  grids++;
 }
 const dimensions=[4,8].map(k=>{const r=selectGlobal({n:16,k,costs:[0],lowerBound:()=>1,evaluate:()=>{throw Error('zero budget search');},expansionBudget:0});if(r.totalCandidates!==choose(16,k)||r.unresolvedCandidates!==r.totalCandidates||r.certified||r.work!==0||r.globalLowerBound!==1)throw Error('16-landmark accounting');return {k,totalCandidates:r.totalCandidates};});
 return {status:'executed_isolated_js_synthetic',seed:81231,grids,boundChecks,exactChecks,budgetChecks,fullWork,certifiedWork,fullCalls,certifiedCalls,branchPruned,leafPruned,dimensions};
}
console.log(JSON.stringify(regression(createPlanner,makeGridBranchBounds,selectGlobal,indices,choose,popcount),null,2));
