import {indices,popcount} from './global_certified_landmarks.mjs';
import {mean,rng} from './learned_global_order.mjs';

function policyFeatures(children,best,X,b,k){
 if(children.length!==2)throw Error('expected two children');
 const n=X.length,base=b.costs.reduce((x,y)=>x+y+1,0),all=(1<<n)-1;
 function features(a){
  const sel=indices(a.mask),rest=indices(a.remaining),avg=(ids,j)=>ids.length?mean(ids.map(i=>X[i][j])):0;
  const sum=b.costs.reduce((s,_,q)=>s+b.lowerBound(a.mask,q),0);
  return [a.lb/base,sum/base,a.minMask/all,popcount(a.mask)/k,rest.length/n,a.need/k,Math.log2(a.count+1)/n,avg(sel,0),avg(rest,0),avg(sel,6),avg(rest,6),best?Math.max(-2,Math.min(2,(best.objective-a.lb)/base)):0];
 }
 const a=features(children[0]),z=features(children[1]);
 return [1,...z.map((v,i)=>Math.max(-2,Math.min(2,v-a[i])))];
}

function probability(weights,x){
 if(weights.length!==x.length||weights.some(v=>!Number.isFinite(v))||x.some(v=>!Number.isFinite(v)))throw Error('invalid policy input');
 const z=Math.max(-20,Math.min(20,x.reduce((s,v,i)=>s+v*weights[i],0)));
 return 1/(1+Math.exp(-z));
}

function makeEpisodePolicy(weights,X,b,k,random=null){
 const trajectory=[];
 function chooseChild(children,best){
  const x=policyFeatures(children,best,X,b,k),p=probability(weights,x),action=random?+(random()<p):+(p>=.5);
  if(random)trajectory.push({x,p,action});
  return action;
 }
 return {chooseChild,trajectory};
}

function costOf(r){return r.work+.1*r.visitedBranchNodes+.05*r.choiceCalls;}

function trainPolicy(fixtures,selectGlobal,seed,epochs){
 const random=rng(seed),weights=[1.5,...Array(12).fill(0)],history=[];
 let episodes=0,decisions=0;
 for(let epoch=0;epoch<epochs;epoch++){
  const grad=weights.map(()=>0),rewards=[],work=[];
  for(const {f,reference} of fixtures){
   const episode=makeEpisodePolicy(weights,f.X,f.b,f.k,random);
   const r=selectGlobal({n:f.n,k:f.k,costs:f.b.costs,lowerBound:f.b.lowerBound,evaluate:f.evaluate,tiePruning:true,branchChoice:episode.chooseChild});
   if(!r.certified||r.best.mask!==reference.best.mask||r.best.objective!==reference.best.objective)throw Error('training certificate mismatch');
   const reward=-Math.log(costOf(r)/costOf(reference));
   if(!Number.isFinite(reward)||episode.trajectory.length!==r.choiceCalls)throw Error('invalid trajectory');
   for(const t of episode.trajectory)for(let j=0;j<weights.length;j++)grad[j]+=reward*(t.action-t.p)*t.x[j];
   episodes++;decisions+=r.choiceCalls;rewards.push(reward);work.push(r.work);
  }
  for(let j=0;j<grad.length;j++)grad[j]/=fixtures.length;
  const norm=Math.hypot(...grad),scale=norm>5?5/norm:1;
  for(let j=0;j<weights.length;j++)weights[j]=Math.max(-10,Math.min(10,weights[j]+.06*scale*grad[j]));
  history.push({epoch:epoch+1,meanReward:mean(rewards),meanWork:mean(work),gradientNorm:norm});
 }
 return {seed,epochs,episodes,decisions,weights,history};
}

export {policyFeatures,probability,makeEpisodePolicy,costOf,trainPolicy};
