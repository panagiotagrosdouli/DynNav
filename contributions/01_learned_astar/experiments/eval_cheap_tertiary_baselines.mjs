import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { grid, predict, landmarks, alt, search, rankFeatures, searchLazy } from './plateau_search_core.mjs';
function evaluate(inputs,hist,prior,anchor){
 const maps=inputs.map(x=>grid(x.raw));for(let i=0;i<maps.length;i++)if(JSON.stringify(maps[i].summary)!==JSON.stringify(hist.maps[i]))throw Error("reconstruction mismatch");
 const allDS=maps.map(m=>landmarks(m).ds);
 const scorers={
 euclidean:(m,u,s,t)=>Math.hypot(u%m.w-t%m.w,Math.floor(u/m.w)-Math.floor(t/m.w))/Math.hypot(m.w,m.h),
 straight_line:(m,u,s,t)=>{let x=s%m.w,y=Math.floor(s/m.w),dx=t%m.w-x,dy=Math.floor(t/m.w)-y;return Math.abs(dx*(Math.floor(u/m.w)-y)-dy*(u%m.w-x))/Math.max(1,Math.hypot(dx,dy)*Math.hypot(m.w,m.h));},
 low_degree:(m,u)=>m.nb(u).length/4,
 high_degree:(m,u)=>-m.nb(u).length/4,
 low_alt_gap:(m,u,s,t,c,h)=>(h-m.man(u,t))/m.n,
 high_alt_gap:(m,u,s,t,c,h)=>-(h-m.man(u,t))/m.n
 };
 const names=["classic",...Object.keys(scorers)];
 const folds=prior.folds.map((f,i)=>{const m=maps[1-i],ds=allDS[1-i],idx=([x,y])=>(y-m.ymin)*m.w+x-m.xmin;
 const budgets=[4,8,16].map(k=>{let ref=anchor.folds[i].budgets.find(b=>b.k===k);let trials=f.trials.map((t,j)=>{let s=idx(t.start),g=idx(t.goal),gd=m.bfs(g).d,C=gd[s];if(C!==t.oracle)throw Error("oracle mismatch");let row={start:t.start,goal:t.goal,oracle:C,learned_anchor:ref.trials[j].methods["0.25"].expanded,methods:{}};for(let name of names){let q=search(m,s,g,k,name==="classic"?"classic":"cheap",scorers[name],ds,gd,C);if(q.cost!==C||!q.path_valid)throw Error("cost/path");row.methods[name]=q.expanded;}if(row.methods.classic!==t["alt"+k].expanded)throw Error("baseline drift");return row;});
 const base=trials.reduce((s,t)=>s+t.methods.classic,0),summary=[...names,"learned_anchor"].map(name=>{let total=trials.reduce((s,t)=>s+(name==="learned_anchor"?t.learned_anchor:t.methods[name]),0);return {name,mean:total/trials.length,saving_pct:100*(1-total/base)};});return {k,summary,trials};});return {site:f.test,budgets};});
 return {status:"executed_exploratory_cheap_tertiary_baselines",scope:"Six deterministic nonlearned tertiary preferences plus classical, same exact integer f,h primary pair, fixed normalized bounded secondary perturbation. Learned anchored outcomes copied for paired comparison, not rerun here. Exposed development queries and post-hoc controls; best observed comparator is descriptive, not selected on independent validation. No timing.",folds,physical_trials:0};
}

const historical=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
const prior=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
const inputs=historical.source_files.map(f=>{const b=fs.readFileSync(path.join(process.argv[4],f.path));if(b.length!==f.bytes||crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')!==f.sha)throw Error('source identity mismatch');return {...f,raw:b.toString('utf8')};});
const anchor=JSON.parse(fs.readFileSync(process.argv[5],'utf8'));
console.log(JSON.stringify(evaluate(inputs,historical,prior,anchor),null,2));
