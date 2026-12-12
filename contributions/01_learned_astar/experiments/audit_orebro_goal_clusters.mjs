import fs from 'node:fs';

function audit(r){
 const names=['learned_Intel Research Lab','learned_MIT CSAIL','euclidean'];
 const comparisons=[...names.map(n=>[n,'classic']),...names.slice(0,2).map(n=>[n,'euclidean'])];
 const groups=new Map(),seen=new Set();
 for(const row of r.trials){const key=row.s+':'+row.t;if(seen.has(key))throw Error('duplicate');seen.add(key);if(!groups.has(row.t))groups.set(row.t,[]);groups.get(row.t).push(row);for(const q of Object.values(row.methods))if(q.cost!==row.cost||!Number.isInteger(q.expanded)||q.expanded<q.below||q.expanded!==q.below+q.plateau||q.expanded<row.methods.oracle.expanded)throw Error('bad evidence');}
 if(groups.size!==12||r.trials.length!==96||[...groups.values()].some(g=>g.length!==8))throw Error('cluster mismatch');
 const clusters=[...groups.values()];
 let state=20261213;const rand=()=>{state=(Math.imul(state,1664525)+1013904223)>>>0;return state/4294967296;};
 const draws=Array.from({length:20000},()=>Array.from({length:clusters.length},()=>Math.floor(rand()*clusters.length)));
 const quantile=(a,p)=>{let i=(a.length-1)*p,j=Math.floor(i);return a[j]+(a[Math.min(j+1,a.length-1)]-a[j])*(i-j);};
 const effects=comparisons.map(([method,reference])=>{
 const sums=clusters.map(g=>g.reduce(([a,b],row)=>[a+row.methods[method].expanded,b+row.methods[reference].expanded],[0,0]));
 const effect=indices=>{let a=0,b=0;for(let i of indices){a+=sums[i][0];b+=sums[i][1];}return 100*(1-a/b);};
 const observed=effect(sums.map((_,i)=>i)),boot=draws.map(effect).sort((a,b)=>a-b);
 return {method,reference,saving_pct:observed,percentile_95_ci:[quantile(boot,.025),quantile(boot,.975)],wins:r.trials.filter(q=>q.methods[method].expanded<q.methods[reference].expanded).length,ties:r.trials.filter(q=>q.methods[method].expanded===q.methods[reference].expanded).length,losses:r.trials.filter(q=>q.methods[method].expanded>q.methods[reference].expanded).length};});
 const total=n=>r.trials.reduce((s,row)=>s+row.methods[n].expanded,0),den=total('classic')-total('oracle');
 if(den<=0)throw Error('no oracle headroom');
 return {status:'executed_descriptive_goal_cluster_audit',seed:20261213,bootstrap_draws:20000,goal_clusters:12,queries:96,effects,aggregate_headroom_recovered:names.map(method=>({method,pct:100*(total('classic')-total(method))/den})),limits:'Resampling goals within one site, conditional on fixed map and fixed models. Unadjusted exploratory intervals, not a population-of-sites interval or a confirmatory significance test.'};
}
const file=process.argv[2];if(!file)throw Error('usage: node audit_orebro_goal_clusters.mjs <pilot.json>');
console.log(JSON.stringify(audit(JSON.parse(fs.readFileSync(file,'utf8'))),null,2));
