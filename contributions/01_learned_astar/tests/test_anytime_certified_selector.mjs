import {createPlanner} from '../code/optimal_grid_planner.mjs';
import {makeGridBranchBounds,selectGlobal,indices} from '../code/global_certified_landmarks.mjs';
import {createAnytimeSelector} from '../code/anytime_certified_selector.mjs';
function synthetic(){
 let checks=0,selectorChecks=0;
 for(let seed=1;seed<=12;seed++){
  const w=9,h=8,g=Array.from({length:w*h},(_,i)=>+(i<w||i%w===0||((i*71+seed*31+i*i*17)%19)>4)),p=createPlanner(w,h,g,{landmarkCount:8}),cal=[{s:0,t:8},{s:0,t:63},{s:8,t:63}];
  const b=makeGridBranchBounds(w,h,g,p.landmarkIds,cal);
  for(const mode of ['classic','euclidean','eager','lazy'])for(const q of cal){
   const opt={mode,predict:()=>.1,landmarkIndices:[0,2,4]},one=p.plan(q.s,q.t,opt),r=p.startPlan(q.s,q.t,opt);let last;
   for(let j=0;j<=one.expanded;j++){last=r.advance(j);if(JSON.stringify(last)!==JSON.stringify(p.plan(q.s,q.t,{...opt,expansionLimit:j})))throw Error('A* slice mismatch');checks++;}
   if(JSON.stringify(last)!==JSON.stringify(one))throw Error('A* final mismatch');
  }
  const opts={n:8,k:3,costs:b.costs,lowerBound:b.lowerBound,startSearch:(mask,q)=>p.startPlan(cal[q].s,cal[q].t,{mode:'euclidean',landmarkIndices:indices(mask)})};
  const reference=selectGlobal({n:8,k:3,costs:b.costs,lowerBound:b.lowerBound,tiePruning:true,evaluate:(mask,q,limit)=>p.plan(cal[q].s,cal[q].t,{mode:'euclidean',landmarkIndices:indices(mask),expansionLimit:limit})});
  for(const warmMask of [null,7,224]){
   const r=createAnytimeSelector({...opts,warmMask}),one=createAnytimeSelector({...opts,warmMask}).advance(Infinity);let prev=r.snapshot();
   for(const cap of [0,1,7,20,50,100,200,500,1000,Infinity]){
    const v=r.advance(cap);if(v.work>cap||v.globalLowerBound<prev.globalLowerBound||v.best&&prev.best&&v.best.objective>prev.best.objective||v.globalLowerBound>reference.best.objective)throw Error('certificate monotonicity');prev=v;selectorChecks++;
   }
   if(!prev.certified||prev.best.mask!==reference.best.mask||prev.best.objective!==reference.best.objective||prev.work!==one.work||prev.calls!==one.calls)throw Error('selector mismatch');
  }
 }
 return {checks,selectorChecks};
}
console.log(JSON.stringify(synthetic()));
