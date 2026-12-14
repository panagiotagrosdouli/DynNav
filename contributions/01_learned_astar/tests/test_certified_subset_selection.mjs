import {createPlanner} from '../code/optimal_grid_planner.mjs';
import {selectCertified} from '../code/certified_subset_selection.mjs';
function regression(createPlanner,selectCertified){
 let cases=0,capChecks=0,selectorChecks=0;
 for(let mask=0;mask<512;mask++){
  const g=Array.from({length:9},(_,i)=>(mask>>i)&1),p=createPlanner(3,3,g,{landmarkCount:4});
  for(let s=0;s<9;s++)for(let t=0;t<9;t++){
   const full=p.plan(s,t,{mode:"euclidean"});cases++;
   for(const limit of new Set([0,Math.max(0,full.expanded-1),full.expanded])){
    const a=p.plan(s,t,{mode:"euclidean",expansionLimit:limit});
    if(limit<full.expanded){if(a.status!=="expansion_limit"||a.expanded!==limit||a.cost!==null||a.path.length)throw Error("cap semantics");}
    else if(JSON.stringify(a)!==JSON.stringify(full))throw Error("uncapped equivalence");
    capChecks++;
   }
  }
 }
 let seed=34128;const rand=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};
 for(let trial=0;trial<1000;trial++){
  const N=2+Math.floor(rand()*7),Q=1+Math.floor(rand()*5),floor=Array.from({length:Q},()=>1+Math.floor(rand()*4)),M=Array.from({length:N},()=>floor.map(x=>x+Math.floor(rand()*6)));
  const order=Array.from({length:N},(_,i)=>i);for(let j=N-1;j>0;j--){const k=Math.floor(rand()*(j+1));[order[j],order[k]]=[order[k],order[j]];}
  const totals=M.map(row=>row.reduce((s,v)=>s+v,0)),win=order.slice().sort((a,b)=>totals[a]-totals[b]||a-b)[0];
  for(const cap of [false,true])for(const reorder of [false,true]){
   const a=selectCertified(N,Q,order,(i,q,limit)=>M[i][q]>limit?{status:"expansion_limit",expanded:limit}:{status:"found",cost:floor[q]-1,expanded:M[i][q]},{cap,reorder});
   if(a.index!==win||a.objective!==totals[win]||a.work>totals.reduce((s,v)=>s+v,0))throw Error("selector mismatch");
   selectorChecks++;
  }
 }
 return {endpointCases:cases,capChecks,selectorChecks};
}
console.log(JSON.stringify(regression(createPlanner,selectCertified),null,2));
