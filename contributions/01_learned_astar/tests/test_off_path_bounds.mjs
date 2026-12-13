import {createPlanner} from '../code/optimal_grid_planner.mjs';
import {indices} from '../code/global_certified_landmarks.mjs';
import {makeCombinedBounds} from '../code/off_path_bounds.mjs';
import {createAnytimeSelector} from '../code/anytime_certified_selector.mjs';
function testOffPath(){
 let checks=0,strict=0,winners=0;
 for(let seed=1;seed<=20;seed++){
  const w=9,h=8,g=Array.from({length:w*h},(_,i)=>+(i<w||i%w===0||((i*71+seed*31+i*i*17)%19)>4)),p=createPlanner(w,h,g,{landmarkCount:8}),cal=[{s:0,t:8},{s:0,t:63},{s:8,t:63}];
  const b=makeCombinedBounds(w,h,g,p.landmarkIds,cal);
  for(let m=0;m<256;m++)for(let q=0;q<cal.length;q++){
   const r=p.plan(cal[q].s,cal[q].t,{mode:'euclidean',landmarkIndices:indices(m)}),x=b.lowerBound(m,q),y=b.original.lowerBound(m,q);
   if(x<y||x>r.expanded||r.cost!==b.costs[q])throw Error('invalid combined bound');checks++;if(x>y)strict++;
  }
  for(const k of [3,4]){
   const opts={n:8,k,costs:b.costs,startSearch:(m,q)=>p.startPlan(cal[q].s,cal[q].t,{mode:'euclidean',landmarkIndices:indices(m)})};
   const a=createAnytimeSelector({...opts,lowerBound:b.original.lowerBound}).advance(Infinity),c=createAnytimeSelector({...opts,lowerBound:b.lowerBound}).advance(Infinity);
   if(!a.certified||!c.certified||JSON.stringify(a.best)!==JSON.stringify(c.best))throw Error('winner mismatch');winners++;
  }
 }
 return {checks,strict,winners};
}
console.log(JSON.stringify(testOffPath()));
