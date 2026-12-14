import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { grid, predict, landmarks, alt, search, rankFeatures, searchLazy } from './plateau_search_core.mjs';
function evaluate(inputs,hist,prior){
 function rng(seed){return ()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};}
 function fit(m,ds,k,trainRows,seed){
 const random=rng(seed),pick=a=>a[Math.floor(random()*a.length)],pairs=[];let used=0,skipped=0;
 const idx=([x,y])=>(y-m.ymin)*m.w+x-m.xmin;
 for(const t of trainRows){let s=idx(t.start),g=idx(t.goal),sd=m.bfs(s).d,gd=m.bfs(g).d,C=gd[s],pos=[],neg=[];
 for(const u of m.largest){let h=alt(m,u,g,ds,k),c=sd[u];if(c+h!==C)continue;let x=rankFeatures(m,u,g,c,h);if(c+gd[u]===C)pos.push(x);else neg.push(x);}
 if(!pos.length||!neg.length){skipped++;continue;}used++;
 for(let i=0;i<64;i++)pairs.push([pick(pos),pick(neg)]);
 }
 if(!pairs.length)throw Error("no ranking pairs");
 // One-hidden-layer shared scoring MLP; smaller score is preferred. Pairwise logistic loss.
 const D=12,H=12,A=Array.from({length:H},()=>Array.from({length:D+1},()=>.2*(random()-.5))),B=Array.from({length:H},()=>.2*(random()-.5));
 function forward(x){let z=A.map(a=>Math.tanh(a[D]+x.reduce((s,v,j)=>s+v*a[j],0)));return {z,score:z.reduce((s,v,j)=>s+v*B[j],0)};}
 const losses=[];
 for(let epoch=0;epoch<24;epoch++){let loss=0;for(let i=0;i<pairs.length;i++){let [p,n]=pairs[Math.floor(random()*pairs.length)],fp=forward(p),fn=forward(n),delta=fp.score-fn.score,q=1/(1+Math.exp(-delta)),lr=.015;loss+=Math.log1p(Math.exp(delta));for(let j=0;j<H;j++){let b=B[j],gp=q*b*(1-fp.z[j]**2),gn=-q*b*(1-fn.z[j]**2);for(let l=0;l<=D;l++)A[j][l]-=lr*(gp*(l===D?1:p[l])+gn*(l===D?1:n[l])+.0001*A[j][l]);B[j]-=lr*(q*(fp.z[j]-fn.z[j])+.0001*b);}}losses.push(loss/pairs.length);}
 return {predict:x=>forward(x).score,A,B,losses,pairs:pairs.length,used,skipped};
 }
 const maps=inputs.map(x=>grid(x.raw));for(let i=0;i<maps.length;i++)if(JSON.stringify(maps[i].summary)!==JSON.stringify(hist.maps[i]))throw Error("reconstruction mismatch");
 const allDS=maps.map(m=>landmarks(m).ds);
 const folds=prior.folds.map((f,i)=>{const m=maps[1-i],ds=allDS[1-i],train=maps[i],tds=allDS[i],weights=hist.folds[i].weights,trainRows=prior.folds[1-i].trials,idx=([x,y])=>(y-m.ymin)*m.w+x-m.xmin;
 const budgets=[4,8,16].map(k=>{const model=fit(train,tds,k,trainRows,202612120+k+i*100);const trials=f.trials.map(t=>{let s=idx(t.start),g=idx(t.goal),gd=m.bfs(g).d,C=gd[s];if(C!==t.oracle)throw Error('oracle mismatch');let row={start:t.start,goal:t.goal,oracle:C};for(const mode of ["classic","neural","rank","oracle"]){row[mode]=search(m,s,g,k,mode,mode==="rank"?model.predict:weights,ds,gd,C);if(row[mode].cost!==C||!row[mode].path_valid)throw Error("cost/path");}if(row.classic.expanded!==t["alt"+k].expanded||row.neural.expanded!==t["alt"+k+"_neural_tie"].expanded)throw Error("baseline drift");if(row.rank.expanded<row.oracle.expanded)throw Error("oracle floor");return row;});
 const sum=fn=>trials.reduce((a,t)=>a+fn(t),0),base=sum(t=>t.classic.expanded),rank=sum(t=>t.rank.expanded),floor=sum(t=>t.oracle.expanded);
 return {k,model:{A:model.A,B:model.B,losses:model.losses,pairs:model.pairs,used_queries:model.used,skipped_queries:model.skipped},summary:{queries:trials.length,mean_classic:base/trials.length,mean_neural:sum(t=>t.neural.expanded)/trials.length,mean_rank:rank/trials.length,mean_oracle:floor/trials.length,rank_saving_pct:100*(1-rank/base),headroom_recovered_fraction:(base-rank)/(base-floor),rank_wins:trials.filter(t=>t.rank.expanded<t.classic.expanded).length,rank_losses:trials.filter(t=>t.rank.expanded>t.classic.expanded).length,zero_headroom_harm:trials.filter(t=>t.classic.expanded===t.oracle.expanded&&t.rank.expanded>t.classic.expanded).length,rank_calls:sum(t=>t.rank.neural_calls)},trials};});
 return {site:f.test,train_site:f.train,budgets};});
 return {status:"executed_exploratory_pairwise_plateau_mlp",scope:"Six 12-12-1 tanh pairwise rankers, 24 stochastic epochs, 64 positive/negative pairs per eligible opposite-site development query; fixed ALT primary. Labels use exact BFS on training site only. Reuses exposed 144 generated queries on two real recorded LiDAR maps; no independent confirmation. Path validity checked in memory on every search, no path coordinates retained. No timing or physical claims.",maps:maps.map(x=>x.summary),folds,physical_trials:0};
}

const historical=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
const prior=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
const inputs=historical.source_files.map(f=>{const b=fs.readFileSync(path.join(process.argv[4],f.path));if(b.length!==f.bytes||crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')!==f.sha)throw Error('source identity mismatch');return {...f,raw:b.toString('utf8')};});
const result=evaluate(inputs,historical,prior);
console.log(JSON.stringify(result,null,2));
