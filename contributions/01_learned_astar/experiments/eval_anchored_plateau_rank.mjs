import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { grid, predict, landmarks, alt, search, rankFeatures, searchLazy } from './plateau_search_core.mjs';
function evaluate(inputs,hist,prior,models){
 const maps=inputs.map(x=>grid(x.raw));for(let i=0;i<maps.length;i++)if(JSON.stringify(maps[i].summary)!==JSON.stringify(hist.maps[i]))throw Error("reconstruction mismatch");
 const allDS=maps.map(m=>landmarks(m).ds);
 const folds=prior.folds.map((f,i)=>{const m=maps[1-i],ds=allDS[1-i],idx=([x,y])=>(y-m.ymin)*m.w+x-m.xmin;
 const budgets=[4,8,16].map(k=>{const b=models.folds[i].budgets.find(b=>b.k===k),{A,B}=b.model,predict=x=>A.reduce((s,a,j)=>s+B[j]*Math.tanh(a[12]+x.reduce((t,v,l)=>t+v*a[l],0)),0);
 const alphas=[0,.25,1,4,16],trials=f.trials.map(t=>{let s=idx(t.start),g=idx(t.goal),gd=m.bfs(g).d,C=gd[s];if(C!==t.oracle)throw Error("oracle mismatch");let row={start:t.start,goal:t.goal,oracle:C,methods:{}};for(const alpha of alphas){let q=search(m,s,g,k,alpha===0?"classic":"rank",{alpha,predict},ds,gd,C);if(q.cost!==C||!q.path_valid||q.expanded<b.trials.find(z=>JSON.stringify(z.start)===JSON.stringify(t.start)&&JSON.stringify(z.goal)===JSON.stringify(t.goal)).oracle.expanded)throw Error("cost/path/floor");row.methods[alpha]=q;}if(row.methods[0].expanded!==t["alt"+k].expanded)throw Error("baseline drift");return row;});
 const summary=alphas.map(alpha=>{let base=trials.reduce((s,t)=>s+t.methods[0].expanded,0),total=trials.reduce((s,t)=>s+t.methods[alpha].expanded,0);return {alpha,mean:total/trials.length,saving_pct:100*(1-total/base),wins:trials.filter(t=>t.methods[alpha].expanded<t.methods[0].expanded).length,losses:trials.filter(t=>t.methods[alpha].expanded>t.methods[0].expanded).length,calls:trials.reduce((s,t)=>s+t.methods[alpha].neural_calls,0)};});return {k,summary,trials};});return {site:f.test,budgets};});
 return {status:"executed_exploratory_classical_anchored_rank_ablation",scope:"Frozen prior plateau MLP score bounded with tanh and added to classical secondary h. Five alpha values, chosen after prior negative result, not a prospective test. Alpha .25 preserves ordering between distinct integer h values and only changes ties; no guarantee of reduced expansions. Same two sites and exposed queries. All paths checked in memory. No runtime or physical inference.",folds,physical_trials:0};
}

const historical=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
const prior=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
const inputs=historical.source_files.map(f=>{const b=fs.readFileSync(path.join(process.argv[4],f.path));if(b.length!==f.bytes||crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')!==f.sha)throw Error('source identity mismatch');return {...f,raw:b.toString('utf8')};});
const models=JSON.parse(fs.readFileSync(process.argv[5],'utf8'));
const result=evaluate(inputs,historical,prior,models);
console.log(JSON.stringify(result,null,2));
