import {indices,popcount} from './global_certified_landmarks.mjs';
import {mean,rankPredict} from './learned_global_order.mjs';

function branchFeatures(a,X,b,k){
 const n=X.length,base=b.costs.reduce((x,y)=>x+y+1,0),sum=m=>b.costs.reduce((s,_,q)=>s+b.lowerBound(m,q),0);
 const selected=indices(a.mask),rest=indices(a.remaining);
 // Feasible completion from exact bound, with gap as secondary and mask as tertiary.
 let completion=a.mask;
 for(let j=0;j<a.need;j++){
  const candidates=rest.filter(i=>!(completion&(1<<i))).map(i=>({i,lb:sum(completion|(1<<i))}));
  candidates.sort((u,v)=>u.lb-v.lb||X[v.i][0]-X[u.i][0]||u.i-v.i);
  completion|=1<<candidates[0].i;
 }
 const gap=ids=>ids.length?mean(ids.map(i=>X[i][0])):0;
 const singles=ids=>ids.length?mean(ids.map(i=>X[i][6])):0;
 return [a.lb/base,sum(a.mask)/base,sum(completion)/base,popcount(a.mask)/k,rest.length/n,a.need/k,Math.log2(a.count+1)/n,gap(selected),gap(rest),singles(selected),singles(rest),a.minMask/((1<<n)-1)];
}

function branchPolicy(kind,X,b,k,models=[]){
 const cache=new Map();let featureCalls=0,modelCalls=0;
 const features=a=>{const key=a.mask+':'+a.remaining+':'+a.need;if(!cache.has(key)){cache.set(key,branchFeatures(a,X,b,k));featureCalls++;}return cache.get(key);};
 const score=(a,best)=>{
  if(kind==='min_mask')return a.minMask;
  if(kind==='lower_bound')return a.lb;
  if(kind==='greedy_completion')return features(a)[2];
  if(kind==='learned'){modelCalls+=models.length;return mean(models.map(m=>rankPredict(m,features(a))));}
  throw Error('unknown policy');
 };
 return {score,stats:()=>({featureCalls,modelCalls,cachedBranches:cache.size})};
}

export {branchFeatures,branchPolicy};
