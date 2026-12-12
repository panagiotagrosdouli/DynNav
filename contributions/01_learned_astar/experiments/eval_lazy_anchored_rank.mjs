import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { grid, predict, landmarks, alt, search, rankFeatures, searchLazy } from './plateau_search_core.mjs';
function evaluate(inputs,hist,prior,models,anchor){
 const maps=inputs.map(x=>grid(x.raw));for(let i=0;i<maps.length;i++)if(JSON.stringify(maps[i].summary)!==JSON.stringify(hist.maps[i]))throw Error("reconstruction mismatch");
 const allDS=maps.map(m=>landmarks(m).ds);
 const folds=prior.folds.map((f,i)=>{const m=maps[1-i],ds=allDS[1-i],idx=([x,y])=>(y-m.ymin)*m.w+x-m.xmin;
 const budgets=[4,8,16].map(k=>{const b=models.folds[i].budgets.find(b=>b.k===k),a=anchor.folds[i].budgets.find(b=>b.k===k),{A,B}=b.model,predict=x=>A.reduce((s,a,j)=>s+B[j]*Math.tanh(a[12]+x.reduce((t,v,l)=>t+v*a[l],0)),0);
 const trials=f.trials.map((t,j)=>{let s=idx(t.start),g=idx(t.goal),C=m.bfs(g).d[s],ref=a.trials[j].methods["0.25"],q=searchLazy(m,s,g,k,ds,predict,C);if(C!==t.oracle||q.cost!==C||q.expanded!==ref.expanded||q.below!==ref.below||q.plateau!==ref.plateau||q.offers!==ref.neural_calls||q.calls>q.offers||!q.path_valid)throw Error("lazy mismatch");return {start:t.start,goal:t.goal,reference_calls:ref.neural_calls,...q};});
 let sum=fn=>trials.reduce((s,t)=>s+fn(t),0),full=sum(t=>t.reference_calls),lazy=sum(t=>t.calls);
 return {k,summary:{queries:trials.length,mean_expansions:sum(t=>t.expanded)/trials.length,eager_calls:full,lazy_calls:lazy,call_reduction_pct:100*(1-lazy/full),singleton_pops:sum(t=>t.unscoredSingletons)},trials};});
 return {site:f.test,budgets};});
 return {status:"executed_lazy_anchored_tiebreak_equivalence",scope:"Frozen alpha=.25 anchored model; bucket queue compares f then integer h, lazy scoring only when >=2 live candidates in best bucket; stable serial order. Exactly matches retained eager expansion, below/plateau counts and offers across exposed queries. Array filtering and scan per bucket may add overhead, so inference-call savings are not runtime savings. No physical or independent-site evidence.",folds,physical_trials:0};
}

const historical=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
const prior=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
const inputs=historical.source_files.map(f=>{const b=fs.readFileSync(path.join(process.argv[4],f.path));if(b.length!==f.bytes||crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')!==f.sha)throw Error('source identity mismatch');return {...f,raw:b.toString('utf8')};});
const models=JSON.parse(fs.readFileSync(process.argv[5],'utf8'));
const anchor=JSON.parse(fs.readFileSync(process.argv[6],'utf8'));
const result=evaluate(inputs,historical,prior,models,anchor);
console.log(JSON.stringify(result,null,2));
