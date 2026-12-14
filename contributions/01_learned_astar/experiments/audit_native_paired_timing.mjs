// Secondary paired analysis of archived native real-map experiment.
import fs from 'node:fs';
function audit(csv){
 const [header,...lines]=csv.trim().split(/\r?\n/),keys=header.split(","),rows=lines.map(l=>Object.fromEntries(l.split(",").map((x,i)=>[keys[i],Number(x)])));
 const mean=a=>a.reduce((s,v)=>s+v,0)/a.length;
 const quant=(a,p)=>{let b=[...a].sort((a,b)=>a-b),i=(b.length-1)*p,k=Math.floor(i);return b[k]+(i-k)*(b[Math.min(k+1,b.length-1)]-b[k])};
 let result=[];
 for(let fold of [0,1]){let r=rows.filter(x=>x.fold===fold),goals=[...new Set(r.map(x=>x.goal))];if(r.length!==48||goals.length!==12||r.some(x=>x.manhattan_cost!==x.oracle||x.tie_cost!==x.oracle))throw Error("unexpected archive");
 let methods={};for(const m of ["manhattan","raw","tie"]){const e=r.map(x=>x[m+"_expansions"]),t=r.map(x=>x[m+"_ms"]),c=r.map(x=>x[m+"_cost"]-x.oracle);methods[m]={mean_expansions:mean(e),median_ms:quant(t,.5),p95_ms:quant(t,.95),mean_ms:mean(t),optimal:r.length-c.filter(v=>v!==0).length,max_cost_excess:Math.max(...c),mean_cost_excess:mean(c)}}
 // Resample complete goal groups, retaining the four paired queries per goal.
 let state=7701+fold;const rnd=()=>{state=(Math.imul(state,1664525)+1013904223)>>>0;return state/4294967296};
 let bs=[];for(let i=0;i<5000;i++){let sample=[];for(let j=0;j<goals.length;j++){let g=goals[Math.floor(rnd()*goals.length)];sample.push(...r.filter(x=>x.goal===g))}bs.push([mean(sample.map(x=>x.tie_expansions-x.manhattan_expansions)),mean(sample.map(x=>x.tie_ms-x.manhattan_ms))])}
 const paired={tie_expansions_delta:mean(r.map(x=>x.tie_expansions-x.manhattan_expansions)),tie_ms_delta:mean(r.map(x=>x.tie_ms-x.manhattan_ms)),expansions_lower:r.filter(x=>x.tie_expansions<x.manhattan_expansions).length,tie_faster:r.filter(x=>x.tie_ms<x.manhattan_ms).length,goal_cluster_bootstrap_95:{expansions:[quant(bs.map(x=>x[0]),.025),quant(bs.map(x=>x[0]),.975)],ms:[quant(bs.map(x=>x[1]),.025),quant(bs.map(x=>x[1]),.975)]}};
 result.push({fold,n:r.length,goal_clusters:goals.length,methods,paired});
 }return result;
}
console.log(JSON.stringify(audit(fs.readFileSync(process.argv[2]||'contributions/01_learned_astar/results/native_cross_site_trials.csv','utf8')),null,2));
