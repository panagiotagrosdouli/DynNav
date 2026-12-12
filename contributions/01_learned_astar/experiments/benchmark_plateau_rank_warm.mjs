import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { grid, predict, landmarks, alt, search, rankFeatures, searchLazy } from './plateau_search_core.mjs';
function evaluate(inputs,hist,prior,models,reference,clock=()=>Date.now()){
 const reconstructionStart=clock(),maps=inputs.map(x=>grid(x.raw)),reconstruction_ms=clock()-reconstructionStart;
 for(let i=0;i<maps.length;i++)if(JSON.stringify(maps[i].summary)!==JSON.stringify(hist.maps[i]))throw Error("reconstruction mismatch");
 const allDS=maps.map(m=>{let start=clock(),a=landmarks(m);return {ds:a.ds,ms:clock()-start};});
 const folds=prior.folds.map((f,i)=>{const m=maps[1-i],ds=allDS[1-i].ds,idx=([x,y])=>(y-m.ymin)*m.w+x-m.xmin;
 // BFS labels for correctness are precomputed outside timed batches. Search only reads the scalar C (assertions).
 const tasks=f.trials.map(t=>{let s=idx(t.start),g=idx(t.goal),gd=m.bfs(g).d,C=gd[s];if(C!==t.oracle)throw Error("oracle mismatch");return {s,g,C,gd,t};});
 const budgets=[4,8,16].map(k=>{const b=models.folds[i].budgets.find(b=>b.k===k),ref=reference.folds[i].budgets.find(b=>b.k===k),{A,B}=b.model,predict=x=>A.reduce((s,a,j)=>s+B[j]*Math.tanh(a[12]+x.reduce((t,v,l)=>t+v*a[l],0)),0);
 function batch(mode){let total=0;for(let j=0;j<tasks.length;j++){let {s,g,C,gd,t}=tasks[j],q=mode==="lazy"?searchLazy(m,s,g,k,ds,predict,C):search(m,s,g,k,mode==="classic"?"classic":"rank",{alpha:.25,predict},ds,gd,C);if(q.cost!==C||!q.path_valid||q.expanded!==(mode==="classic"?t["alt"+k].expanded:ref.trials[j].expanded))throw Error("timed result mismatch");total+=q.expanded;}return total;}
 const methods=["classic","eager","lazy"];for(let mode of methods)batch(mode);
 const orders=[],runs=[];let seed=20261212+i*100+k;
 for(let round=0;round<6;round++){let order=[...methods];for(let j=order.length-1;j>0;j--){seed=(Math.imul(seed,1664525)+1013904223)>>>0;let l=Math.floor(seed/4294967296*(j+1));[order[j],order[l]]=[order[l],order[j]];}orders.push(order);let row={};for(let mode of order){let start=clock();let checksum=batch(mode);let ms=clock()-start;if(!(ms>0))throw Error("timer resolution");row[mode]={batch_ms:ms,expansion_checksum:checksum};}runs.push(row);}
 const summary=Object.fromEntries(methods.map(mode=>{let a=runs.map(r=>r[mode].batch_ms).sort((a,b)=>a-b),med=(a[2]+a[3])/2;return [mode,{median_batch_ms:med,median_ms_per_query:med/tasks.length,range_batch_ms:[a[0],a.at(-1)]}];}));
 return {k,queries:tasks.length,warmup_batches:3,measured_rounds:6,orders,runs,summary};});return {site:f.test,landmark16_preprocess_ms:allDS[1-i].ms,budgets};});
 return {status:"executed_exploratory_warm_wall_clock_benchmark",scope:"Six randomized-order warm batches of 72 queries per method/site/budget, one warmup each. Date.now coarse wall-clock in isolated JS with unknown hardware/load; no CPU time, cold-start, p95 per query or amortized production claim. BFS oracle outside timed batches; path validation and consistency checks inside all methods; maps and 16 landmark tables prepared separately. Source CLI supports Node timing but was not run independently. Exposed development queries only.",clock:"Date.now milliseconds",reconstruction_ms,folds,physical_trials:0};
}

const historical=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
const prior=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
const inputs=historical.source_files.map(f=>{const b=fs.readFileSync(path.join(process.argv[4],f.path));if(b.length!==f.bytes||crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')!==f.sha)throw Error('source identity mismatch');return {...f,raw:b.toString('utf8')};});
const models=JSON.parse(fs.readFileSync(process.argv[5],'utf8'));
const reference=JSON.parse(fs.readFileSync(process.argv[6],'utf8'));
const result=evaluate(inputs,historical,prior,models,reference);
result.environment={node:process.version,platform:process.platform,arch:process.arch};
console.log(JSON.stringify(result,null,2));
