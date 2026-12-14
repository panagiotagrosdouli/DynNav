import {mean,classicalOrders,rankPredict} from './learned_global_order.mjs';
import {branchPolicy} from './adaptive_branch_policy.mjs';

function hybridFeatures(f){
 const {n,k,b,X}=f,all=(1<<n)-1,base=b.costs.reduce((s,v)=>s+v+1,0),sum=m=>b.costs.reduce((s,_,q)=>s+b.lowerBound(m,q),0);
 const zero=sum(0),full=sum(all),idx=(1<<k)-1;
 const ranks=classicalOrders(X,b),mask=order=>order.slice(0,k).reduce((m,i)=>m|(1<<i),0);
 const gaps=X.map(x=>x[0]),singles=X.map(x=>x[6]),sd=v=>Math.sqrt(mean(v.map(x=>(x-mean(v))**2)));
 return [n/16,k/n,base/b.costs.length/30,zero/base,full/base,sum(idx)/base,sum(mask(ranks.gap))/base,sum(mask(ranks.bound_greedy))/base,sum(all^((1<<(n-k))-1))/base,mean(gaps),sd(gaps),mean(singles),sd(singles),Math.max(...singles),mean(singles.slice(0,k))-mean(singles.slice(k).length?singles.slice(k):singles)];
}

function hybridExecute(f,selectGlobal,name,expansionBudget=Infinity){
 const orders=classicalOrders(f.X,f.b);
 const order=name==='gap'?orders.gap:name==='bound_greedy'?orders.bound_greedy:name==='reverse'?orders.index.slice().reverse():orders.index;
 const policy=name==='greedy_completion'?branchPolicy(name,f.X,f.b,f.k):null;
 if(!['index','greedy_completion','gap','bound_greedy','reverse'].includes(name))throw Error('invalid policy');
 return {...selectGlobal({n:f.n,k:f.k,costs:f.b.costs,lowerBound:f.b.lowerBound,evaluate:f.evaluate,order,tiePruning:true,branchPriority:policy?.score??null,expansionBudget}),policyOverhead:policy?.stats()??null};
}

function hybridScore(models,x,baseline='greedy_completion'){
 const predictions=Object.entries(models).map(([name,group])=>{const values=group.map(m=>rankPredict(m,x));return {name,estimate:mean(values),low:Math.min(...values),high:Math.max(...values)};});
 predictions.sort((a,b)=>b.estimate-a.estimate||a.name.localeCompare(b.name));return predictions;
}

function hybridDecision(models,x,margin,{gated=true,minGain=.03}={}){
 if(!Number.isFinite(margin)||margin<0||!Number.isFinite(minGain)||minGain<0)throw Error('invalid margin');
 const predictions=hybridScore(models,x);
 const best=gated?predictions.slice().sort((a,b)=>b.low-a.low||a.name.localeCompare(b.name))[0]:predictions[0];
 const selected=best&&(gated?best.low-margin>minGain:best.estimate>0)?best.name:'greedy_completion';
 return {selected,predictions,margin,gated,minGain};
}

export {hybridFeatures,hybridExecute,hybridScore,hybridDecision};
