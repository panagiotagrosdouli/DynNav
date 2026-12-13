import {indices,choose,popcount} from './global_certified_landmarks.mjs';

function createAnytimeSelector({n,k,costs,lowerBound,startSearch,warmMask=null,checkpoint=null}){
 if(!Number.isInteger(n)||n<1||n>16||!Number.isInteger(k)||k<1||k>n||!Array.isArray(costs)||!costs.length||costs.some(x=>!Number.isSafeInteger(x)||x<0)||typeof lowerBound!=='function'||typeof startSearch!=='function'||warmMask!==null&&(!Number.isInteger(warmMask)||warmMask<0||warmMask>=2**n||popcount(warmMask)!==k))throw Error('invalid anytime input');
 costs=costs.slice();const qn=costs.length,total=choose(n,k);let work=0,calls=0,slices=0,completed=0,pruned=0,visited=0,best=null,seed=null,active=null,lastBudget=0;
 const safe=x=>{if(!Number.isSafeInteger(x))throw Error('integer overflow');return x;};
 function node(mask,remaining,need){
  if(!need)remaining=0;else if(need===popcount(remaining)){mask|=remaining;remaining=0;need=0;}
  const floors=costs.map((c,q)=>{const f=lowerBound(mask|remaining,q);if(!Number.isSafeInteger(f)||f<c+1)throw Error('invalid bound');return f;});
  return {mask,remaining,need,floors,lb:safe(floors.reduce((s,v)=>s+v,0)),count:choose(popcount(remaining),need),minMask:mask|indices(remaining).slice(0,need).reduce((s,i)=>s|(1<<i),0)};
 }
 const stack=[node(0,2**n-1,k)];
 function leaf(a,warm=false){
  const qs=costs.map((_,i)=>i).sort((i,j)=>a.floors[j]-a.floors[i]||i-j),suffix=Array(qn+1).fill(0);
  for(let z=qn-1;z>=0;z--)suffix[z]=safe(suffix[z+1]+a.floors[qs[z]]);
  return {a,warm,qs,suffix,z:0,partial:0,search:null,spent:0};
 }
 if(warmMask!==null)active=leaf(node(warmMask,0,0),true);
 function exportState(){return JSON.parse(JSON.stringify({version:1,n,k,costs,warmMask,work,calls,slices,completed,pruned,visited,best,seed,lastBudget:lastBudget===Infinity?null:lastBudget,stack:stack.map(({mask,remaining,need})=>({mask,remaining,need})),active:active?{mask:active.a.mask,warm:active.warm,z:active.z,partial:active.partial,spent:active.spent,search:active.search?active.search.exportState():null}:null}));}
 if(checkpoint!==null){
  const c=checkpoint,nonneg=v=>Number.isSafeInteger(v)&&v>=0,validMask=m=>nonneg(m)&&m<2**n&&popcount(m)===k;
  if(c.version!==1||c.n!==n||c.k!==k||c.warmMask!==warmMask||JSON.stringify(c.costs)!==JSON.stringify(costs)||![c.work,c.calls,c.slices,c.completed,c.pruned,c.visited].every(nonneg)||!(c.lastBudget===null||nonneg(c.lastBudget)&&c.lastBudget>=c.work)||!Array.isArray(c.stack))throw Error('invalid selector checkpoint');
  for(const x of [c.best,c.seed])if(x!==null&&(!validMask(x.mask)||!nonneg(x.objective)))throw Error('invalid incumbent');
  if(c.seed&&(c.seed.mask!==warmMask||!c.best||c.best.objective>c.seed.objective))throw Error('invalid warm checkpoint');
  stack.length=0;for(const x of c.stack){if(!nonneg(x.mask)||!nonneg(x.remaining)||x.mask>=2**n||x.remaining>=2**n||(x.mask&x.remaining)||!nonneg(x.need)||x.need>popcount(x.remaining)||popcount(x.mask)+x.need!==k)throw Error('invalid frontier');stack.push(node(x.mask,x.remaining,x.need));}
  work=c.work;calls=c.calls;slices=c.slices;completed=c.completed;pruned=c.pruned;visited=c.visited;best=c.best?{mask:c.best.mask,indices:indices(c.best.mask),objective:c.best.objective}:null;seed=c.seed?{mask:c.seed.mask,objective:c.seed.objective}:null;lastBudget=c.lastBudget===null?Infinity:c.lastBudget;active=null;
  if(c.active!==null){const x=c.active;if(!validMask(x.mask)||typeof x.warm!=='boolean'||x.warm&&(x.mask!==warmMask||seed!==null)||!nonneg(x.z)||x.z>=qn||!nonneg(x.partial)||!nonneg(x.spent)||x.spent>work||x.partial>work||x.search===null&&x.spent!==0||x.search!==null&&x.search.expanded!==x.spent)throw Error('invalid active leaf');active=leaf(node(x.mask,0,0),x.warm);active.z=x.z;active.partial=x.partial;active.spent=x.spent;if(x.search!==null)active.search=startSearch(x.mask,active.qs[x.z],x.search);}
  snapshot();
 }
 function update(mask,objective){if(!best||objective<best.objective||objective===best.objective&&mask<best.mask)best={mask,indices:indices(mask),objective};}
 function activeBound(){const x=active;return safe(x.partial+x.suffix[x.z+1]+Math.max(x.a.floors[x.qs[x.z]],x.search?x.spent+1:0));}
 function snapshot(){
  const unresolved=stack.reduce((s,a)=>s+a.count,0)+(active&&!active.warm?1:0);
  if(completed+pruned+unresolved!==total)throw Error('candidate accounting');
  const lb=Math.min(best?.objective??Infinity,...stack.map(a=>a.lb),active&&!active.warm?activeBound():Infinity);
  return {certified:unresolved===0,best:best?{...best,indices:[...best.indices]}:null,globalLowerBound:lb,absoluteGap:best?best.objective-lb:null,totalCandidates:total,completedCandidates:completed,prunedCandidates:pruned,unresolvedCandidates:unresolved,work,calls,slices,visited,warmObjective:seed?.objective??null};
 }
 function advance(budget=Infinity){
  if(budget!==Infinity&&(!Number.isSafeInteger(budget)||budget<lastBudget))throw Error('invalid cumulative budget');lastBudget=budget;
  while(active||stack.length){
   if(!active){
    const a=stack.pop();visited++;
    if(best&&(a.lb>best.objective||a.lb===best.objective&&a.minMask>best.mask)){pruned+=a.count;continue;}
    if(a.remaining){const bit=a.remaining&-a.remaining,rest=a.remaining^bit;stack.push(node(a.mask,rest,a.need),node(a.mask|bit,rest,a.need-1));continue;}
    if(seed&&a.mask===seed.mask){completed++;update(a.mask,seed.objective);continue;}
    active=leaf(a);
   }
   const x=active,q=x.qs[x.z],threshold=x.warm||!best?Infinity:best.objective-(x.a.mask>best.mask?1:0);
   if(activeBound()>threshold){pruned++;active=null;continue;}
   if(work===budget)break;
   if(!x.search){x.search=startSearch(x.a.mask,q);if(!x.search||typeof x.search.advance!=='function')throw Error('invalid search session');calls++;}
   const limit=Math.min(threshold-x.partial-x.suffix[x.z+1],safe(x.spent+Math.min(budget-work,Number.MAX_SAFE_INTEGER-x.spent)));
   if(limit<x.spent)throw Error('invalid proof limit');
   const r=x.search.advance(limit);slices++;
   if(!r||!Number.isSafeInteger(r.expanded)||r.expanded<x.spent||r.expanded>limit)throw Error('invalid search result');
   work=safe(work+r.expanded-x.spent);x.spent=r.expanded;
   if(r.status==='expansion_limit'){
    if(r.expanded!==limit||r.cost!==null||r.path.length)throw Error('invalid capped search');
    if(activeBound()>threshold){pruned++;active=null;continue;}
    break;
   }
   if(r.status!=='found'||r.cost!==costs[q]||r.expanded<x.a.floors[q])throw Error('incompatible planner');
   x.partial=safe(x.partial+r.expanded);x.z++;x.search=null;x.spent=0;
   if(x.z===qn){update(x.a.mask,x.partial);if(x.warm)seed={mask:x.a.mask,objective:x.partial};else completed++;active=null;}
  }
  return snapshot();
 }
 return {advance,snapshot,exportState};
}

export {createAnytimeSelector};
