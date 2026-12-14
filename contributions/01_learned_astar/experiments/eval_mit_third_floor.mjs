import fs from 'node:fs';
import crypto from 'node:crypto';
import * as core from './plateau_search_core.mjs';
import {createPlanner} from '../code/optimal_grid_planner.mjs';
function evaluate(raw,models,core,createPlanner){
 const scans={};let count=0,used=0;
 for(const line of raw.split(/\r?\n/)){
 if(!line.startsWith('ROBOTLASER1 '))continue;
 const a=line.trim().split(/\s+/),n=Number(a[8]),start=Number(a[2]),fov=Number(a[3]),inc=Number(a[4]);
 if(n!==361||Math.abs(start+Math.PI/2)>1e-5||Math.abs(fov-Math.PI)>1e-5||Math.abs(inc-Math.PI/360)>1e-5)throw Error('scan geometry');
 const range=a.slice(9,9+n).map(Number),rem=Number(a[9+n]),off=10+n+rem;
 if(!Number.isInteger(rem)||rem<0||a.length<off+6)throw Error('remission or pose');
 const [x,y,theta]=a.slice(off,off+3).map(Number);
 if(![x,y,theta,...range].every(Number.isFinite))throw Error('nonfinite scan');
 if(count++%3===0)scans[used++]={x,y,theta,range};
 }
 if(count!==1988)throw Error('scan count');
 const m=core.grid(JSON.stringify({map:scans}));if(m.largest.length<100)throw Error('small component');
 const ids=[...m.largest].sort((a,b)=>a-b),ds=core.landmarks(m).ds;
 let state=20261213;const rand=()=>{state=(Math.imul(state,1664525)+1013904223)>>>0;return state/4294967296;};
 function sample(a,n){a=[...a];if(a.length<n)throw Error('short stratum');for(let i=0;i<n;i++){let j=i+Math.floor(rand()*(a.length-i));[a[i],a[j]]=[a[j],a[i]];}return a.slice(0,n);}
 const goals=sample(ids.filter(u=>m.nb(u).length>=2&&m.bfs(u).q.length>=100),12);
 const planners=new Map([0,4,8,16].map(k=>[k,createPlanner(m.w,m.h,m.g,{landmarkCount:k})]));
 const rankers=models.folds.map(f=>{let {A,B}=f.budgets.find(b=>b.k===16).model;return {name:'learned_'+f.train_site,predict:x=>A.reduce((s,a,j)=>s+B[j]*Math.tanh(a[12]+x.reduce((t,v,l)=>t+v*a[l],0)),0)};});
 const methods=[...Array.from(planners.keys(),k=>({name:'ALT_'+k,k,mode:'classic'})),{name:'ALT16_euclidean',k:16,mode:'euclidean'},...rankers.flatMap(r=>[{name:r.name,k:16,mode:'eager',predict:r.predict},{name:r.name+'_lazy',k:16,mode:'lazy',predict:r.predict}])];
 const rows=[];let certified=0;
 for(const t of goals){const gd=m.bfs(t).d;
 for(const s of sample(ids.filter(u=>gd[u]>=10),8)){
 const C=gd[s],row={s,t,cost:C,methods:{}};
 for(const a of methods){const q=planners.get(a.k).plan(s,t,a);if(q.status!=='found'||q.cost!==C||q.path.length!==C+1||q.path[0]!==s||q.path.at(-1)!==t||q.path.some((v,i)=>!m.g[v]||(i>0&&!m.nb(q.path[i-1]).includes(v))))throw Error('path certificate');certified++;row.methods[a.name]={cost:q.cost,expanded:q.expanded,calls:q.calls};}
 const q=core.search(m,s,t,16,'oracle',null,ds,gd,C);if(q.cost!==C||!q.path_valid)throw Error('oracle');certified++;row.methods.oracle={cost:q.cost,expanded:q.expanded,calls:0};
 for(const a of rankers){let e=row.methods[a.name],l=row.methods[a.name+'_lazy'];if(e.expanded!==l.expanded||e.calls<l.calls)throw Error('lazy mismatch');}
 for(const v of Object.values(row.methods))if(v.expanded<q.expanded&&v!==row.methods.ALT_0&&v!==row.methods.ALT_4&&v!==row.methods.ALT_8)throw Error('oracle bound');rows.push(row);
 }}
 const total=n=>rows.reduce((s,r)=>s+r.methods[n].expanded,0),b=total('ALT_16'),e=total('ALT16_euclidean');
 const summary=Object.keys(rows[0].methods).map(name=>({name,mean:total(name)/rows.length,saving_vs_ALT16_pct:100*(1-total(name)/b),saving_vs_euclidean_pct:100*(1-total(name)/e),calls:rows.reduce((s,r)=>s+r.methods[name].calls,0)}));
 let seed=20261214;const rng=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};const groups=goals.map(t=>rows.filter(r=>r.t===t)),draws=Array.from({length:10000},()=>Array.from({length:groups.length},()=>Math.floor(rng()*groups.length)));
 const effects=rankers.map(r=>{const sums=groups.map(g=>g.reduce(([a,b],x)=>[a+x.methods[r.name].expanded,b+x.methods.ALT16_euclidean.expanded],[0,0]));const v=draws.map(d=>{let a=0,b=0;for(let i of d){a+=sums[i][0];b+=sums[i][1];}return 100*(1-a/b);}).sort((a,b)=>a-b);return {name:r.name,percentile_95_ci_vs_euclidean:[v[249],v[9749]]};});
 return {status:'executed_recorded_raw_pose_exploratory',source_scans:count,used_scans:used,scan_stride:3,seed:20261213,map:m.summary,queries:rows.length,goal_clusters:12,certified,summary,effects,rows,limitations:'Raw laser poses, uncalibrated map reconstruction; MIT institution previously exposed; not independent confirmation or physical execution. Oracle labels and start/goals computed. No timing claims.'};
}
const args=process.argv.slice(2);if(args.length!==2)throw Error('usage: node eval_mit_third_floor.mjs <raw.log> <models.json>');
const pins=["e6dc6aaceb44eaca7b628e59cfff9646ef15205b","6f051306ca4e94a9c46a889685f1e8d48b96fa52"];const data=args.map((file,i)=>{const b=fs.readFileSync(file);if(crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')!==pins[i])throw Error('source identity mismatch');return b.toString('utf8');});
console.log(JSON.stringify(evaluate(data[0],JSON.parse(data[1]),core,createPlanner),null,2));
