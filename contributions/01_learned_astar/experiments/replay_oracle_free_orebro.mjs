import fs from 'node:fs';
import crypto from 'node:crypto';
import { grid } from './plateau_search_core.mjs';
import { createPlanner } from '../code/optimal_grid_planner.mjs';

function replay(raw,models,reference,grid,createPlanner){
 const scans={};let count=0;for(const line of raw.split(/\r?\n/)){if(!line.startsWith('FLASER '))continue;const a=line.trim().split(/\s+/),n=Number(a[1]);if(n!==181||a.length<2+n+6)throw Error('scan');const range=a.slice(2,2+n).map(Number),[x,y,theta]=a.slice(2+n,5+n).map(Number);if(![x,y,theta,...range].every(Number.isFinite))throw Error('scan');scans[count++]={x,y,theta,range};}
 const m=grid(JSON.stringify({map:scans}));if(JSON.stringify(m.summary)!==JSON.stringify(reference.map))throw Error('map drift');const planner=createPlanner(m.w,m.h,m.g,{landmarkCount:16});
 const methods=[{name:'classic',mode:'classic'},{name:'euclidean',mode:'euclidean'},...models.folds.flatMap(f=>{let {A,B}=f.budgets.find(b=>b.k===16).model,predict=x=>A.reduce((s,a,j)=>s+B[j]*Math.tanh(a[12]+x.reduce((t,v,l)=>t+v*a[l],0)),0);return [{name:'learned_'+f.train_site,mode:'eager',predict},{name:'learned_'+f.train_site+'_lazy',mode:'lazy',predict}];})];
 let searches=0,certified=0;const rows=[];
 for(const r of reference.trials){const row={s:r.s,t:r.t,expected_cost:r.cost,methods:{}};
 for(const a of methods){searches++;const q=planner.plan(r.s,r.t,a);if(q.status!=='found'||q.cost!==r.cost||q.expanded!==r.methods[a.name].expanded||q.calls!==r.methods[a.name].calls)throw Error('reference mismatch: '+a.name);
 if(q.path[0]!==r.s||q.path.at(-1)!==r.t||q.path.length!==q.cost+1||q.path.some((v,i)=>!m.g[v]||(i>0&&!m.nb(q.path[i-1]).includes(v))))throw Error('path certificate');certified++;row.methods[a.name]=q;}
 rows.push(row);}
 return {status:'executed_oracle_free_real_map_replay',site:reference.site,queries:rows.length,searches,certified,metadata:planner.metadata,rows,scope:'No per-query oracle inputs to planner. Retained BFS labels and adjacency used only by external replay validator. All returned paths retained.'};
}

const files=process.argv.slice(2);if(files.length!==3)throw Error('usage: node replay_oracle_free_orebro.mjs <raw.log> <model.json> <reference.json>');
const pins=["377161a5cec7cdb59786646d859eb4b49c02c2fa","6f051306ca4e94a9c46a889685f1e8d48b96fa52","a9a1afba6142cc13318b95f770ac31ddde5309d4"];const data=files.map((f,i)=>{const b=fs.readFileSync(f);if(crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')!==pins[i])throw Error('blob mismatch');return b.toString('utf8');});
console.log(JSON.stringify(replay(data[0],JSON.parse(data[1]),JSON.parse(data[2]),grid,createPlanner),null,2));
