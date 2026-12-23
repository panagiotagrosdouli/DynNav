import fs from 'node:fs';
import crypto from 'node:crypto';
import * as core from './plateau_search_core.mjs';
import {createPlanner} from '../code/graph_context_planner.mjs';
function trainAndEval(intelRaw,mitRaw,reference,core,createPlanner,csailRaw){
 function rng(seed){return ()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};}
 const random=rng(39148);
 function sample(a,n){a=[...a];for(let i=0;i<Math.min(n,a.length);i++){let j=i+Math.floor(random()*(a.length-i));[a[i],a[j]]=[a[j],a[i]];}return a.slice(0,n);}
 // Fixed two-hop mean aggregation of local degree; learned readout below.
 const graph=m=>{const d=Array.from({length:m.n},(_,u)=>m.g[u]?m.nb(u).length/4:0);const mean=(u,a)=>{const ns=m.nb(u);return ns.length?ns.reduce((s,v)=>s+a[v],0)/ns.length:0;};const h=d.map((_,u)=>m.g[u]?mean(u,d):0),j=h.map((_,u)=>m.g[u]?mean(u,h):0);return u=>[d[u],h[u],j[u]];};
 const pairs=[],trainQueries=[],trainMaps=[];
 for(const [site,raw] of [["Intel",intelRaw],["CSAIL",csailRaw]]){
 const m=core.grid(raw),ds=core.landmarks(m).ds;
 const context=graph(m);
 trainMaps.push({site,...m.summary});
 const alt=(u,t)=>Math.max(m.man(u,t),...ds.map(d=>Math.abs(d[u]-d[t])));
 for(const t of sample(m.largest,24)){
  const gd=m.bfs(t).d,eligible=m.largest.filter(s=>gd[s]>=20);
  if(!eligible.length)continue;
  const s=sample(eligible,1)[0],sd=m.bfs(s).d,C=gd[s],buckets=new Map();
  for(const u of m.largest){
   const h=alt(u,t),g=sd[u];if(g+h!==C)continue;
   if(!buckets.has(h))buckets.set(h,[[],[]]);
   buckets.get(h)[g+gd[u]===C?0:1].push(u);
  }
  const eligibleBuckets=[...buckets.entries()].filter(([,a])=>a[0].length&&a[1].length);
  if(!eligibleBuckets.length)continue;
  trainQueries.push({site,s,t,cost:C,eligible_buckets:eligibleBuckets.length});
  for(let i=0;i<48;i++){
   const [h,[pos,neg]]=sample(eligibleBuckets,1)[0],u=sample(pos,1)[0],v=sample(neg,1)[0];
   pairs.push([[...core.rankFeatures(m,u,t,sd[u],h),...context(u)],[...core.rankFeatures(m,v,t,sd[v],h),...context(v)]]);
  }
 }
 }
 if(pairs.length<96)throw Error('insufficient training pairs');
 const D=15,mu=Array(D).fill(0),scale=Array(D).fill(0);
 for(const pair of pairs)for(const x of pair)for(let j=0;j<D;j++)mu[j]+=x[j]/(2*pairs.length);
 for(const pair of pairs)for(const x of pair)for(let j=0;j<D;j++)scale[j]+=(x[j]-mu[j])**2/(2*pairs.length);
 for(let j=0;j<D;j++)scale[j]=Math.max(Math.sqrt(scale[j]),.01);
 const standard=x=>x.map((v,j)=>(v-mu[j])/scale[j]);
 const P=pairs.map(pair=>pair.map(standard)),dot=(a,b)=>a.reduce((s,v,j)=>s+v*b[j],0);
 const loss=z=>Math.max(0,z)+Math.log1p(Math.exp(-Math.abs(z)));
 const sig=z=>1/(1+Math.exp(-Math.max(-40,Math.min(40,z))));
 const all=[];
 for(const kind of ['linear','mlp8']){
  const init=rng(9012),W=Array(D).fill(0),H=8,A=Array.from({length:H},()=>Array.from({length:D+1},()=>.15*(init()-.5))),B=Array.from({length:H},()=>.15*(init()-.5));
  const hidden=x=>A.map(a=>Math.tanh(dot(a.slice(0,D),x)+a[D]));
  const score=x=>kind==='linear'?dot(W,x):dot(B,hidden(x));
  const meanLoss=()=>P.reduce((s,[u,v])=>s+loss(score(u)-score(v)),0)/P.length;
  const before=meanLoss(),epochs=30,orderRng=rng(1001);
  for(let epoch=0;epoch<epochs;epoch++){
   const order=P.map((_,i)=>i);
   for(let i=order.length-1;i>0;i--){let j=Math.floor(orderRng()*(i+1));[order[i],order[j]]=[order[j],order[i]];}
   for(const i of order){
    const [u,v]=P[i],grad=sig(score(u)-score(v)),lr=.005;
    if(kind==='linear'){for(let j=0;j<D;j++)W[j]-=lr*(grad*(u[j]-v[j])+.001*W[j]);}
    else{
     const hu=hidden(u),hv=hidden(v),oldB=[...B];
     for(let k=0;k<H;k++){
      B[k]-=lr*(grad*(hu[k]-hv[k])+.001*B[k]);
      const gu=grad*oldB[k]*(1-hu[k]**2),gv=grad*oldB[k]*(1-hv[k]**2);
      for(let j=0;j<=D;j++)A[k][j]-=lr*(gu*(j===D?1:u[j])-gv*(j===D?1:v[j])+.001*A[k][j]);
     }
    }
   }
  }
  const after=meanLoss();if(!Number.isFinite(after))throw Error('nonfinite loss');
  all.push({kind,epochs,before,after,weights:kind==='linear'?{W}:{A,B},predict:x=>score(standard(x))});
 }
 const scans={};let count=0,used=0;
 for(const line of mitRaw.split(/\r?\n/)){
 if(!line.startsWith('ROBOTLASER1 '))continue;
 const a=line.trim().split(/\s+/),n=Number(a[8]),start=Number(a[2]),fov=Number(a[3]),inc=Number(a[4]);
 if(n!==361||Math.abs(start+Math.PI/2)>1e-5||Math.abs(fov-Math.PI)>1e-5||Math.abs(inc-Math.PI/360)>1e-5)throw Error('scan geometry');
 const range=a.slice(9,9+n).map(Number),rem=Number(a[9+n]),off=10+n+rem;
 if(!Number.isInteger(rem)||rem<0||a.length<off+6)throw Error('remission');
 const [x,y,theta]=a.slice(off,off+3).map(Number);
 if(![x,y,theta,...range].every(Number.isFinite))throw Error('nonfinite scan');
 if(count++%3===0)scans[used++]={x,y,theta,range};
 }
 if(count!==1988)throw Error('scan count');
 const tmap=core.grid(JSON.stringify({map:scans}));
 if(JSON.stringify(tmap.summary)!==JSON.stringify(reference.map))throw Error('test map mismatch');
 const testContext=graph(tmap);
 const planner=createPlanner(tmap.w,tmap.h,tmap.g,{landmarkCount:16}),rows=[];
 for(const r of reference.rows){
 const row={s:r.s,t:r.t,cost:r.cost,methods:{}},exact=tmap.bfs(r.t).d[r.s];
 if(exact!==r.cost)throw Error('reference mismatch');
 for(const a of [{kind:'euclidean',mode:'euclidean'},{kind:'classic',mode:'classic'},...all.flatMap(x=>[{...x,mode:'lazy',predict:(f,u)=>x.predict([...f,...testContext(u)])},...([0.05,0.2,0.5].map(alpha=>({kind:x.kind+'_blend_'+alpha,mode:'lazy',predict:(f,u,t)=>Math.atanh(Math.min(.999999,Math.max(-.999999,(1-alpha)*Math.hypot(u%tmap.w-t%tmap.w,Math.floor(u/tmap.w)-Math.floor(t/tmap.w))/Math.hypot(tmap.w,tmap.h)+alpha*Math.tanh(x.predict([...f,...testContext(u)])))))})))])]){
  const q=planner.plan(r.s,r.t,a);
  if(q.status!=='found'||q.cost!==exact||q.path.length!==exact+1||q.path[0]!==r.s||q.path.at(-1)!==r.t||q.path.some((v,i)=>!tmap.g[v]||(i&&!tmap.nb(q.path[i-1]).includes(v))))throw Error('certificate');
  row.methods[a.kind]={expanded:q.expanded,calls:q.calls};
 }
 if(row.methods.euclidean.expanded!==r.methods.ALT16_euclidean.expanded)throw Error('baseline mismatch');
 rows.push(row);
 }
 const groups=[...new Set(rows.map(r=>r.t))].map(t=>rows.filter(r=>r.t===t)),rand=rng(88123);
 const names=Object.keys(rows[0].methods).filter(n=>n!=='euclidean');
 const draws=Array.from({length:20000},()=>groups.map(()=>Math.floor(rand()*groups.length)));
 const effects=names.map(kind=>{const sums=groups.map(g=>g.reduce(([a,b],r)=>[a+r.methods[kind].expanded,b+r.methods.euclidean.expanded],[0,0]));const v=draws.map(d=>{let a=0,b=0;for(const i of d){a+=sums[i][0];b+=sums[i][1];}return 100*(1-a/b);}).sort((a,b)=>a-b);return {kind,ci95:[v[499],v[19499]],wins:rows.filter(r=>r.methods[kind].expanded<r.methods.euclidean.expanded).length,ties:rows.filter(r=>r.methods[kind].expanded===r.methods.euclidean.expanded).length,losses:rows.filter(r=>r.methods[kind].expanded>r.methods.euclidean.expanded).length};});
 const base=rows.reduce((s,r)=>s+r.methods.euclidean.expanded,0);
 const summary=Object.keys(rows[0].methods).map(kind=>{const exp=rows.reduce((s,r)=>s+r.methods[kind].expanded,0);return {kind,mean_expansions:exp/rows.length,saving_vs_euclidean_pct:100*(1-exp/base),calls:rows.reduce((s,r)=>s+r.methods[kind].calls,0)};});
 return {evidence:'exploratory_euclidean_graph_blend_ablation',train_maps:trainMaps,train_queries:trainQueries,pair_count:pairs.length,training_seed:39148,order_seed:1001,initialization_seed:9012,feature_mean:mu,feature_scale:scale,models:all.map(({predict,...a})=>a),test_map:tmap.summary,queries:rows.length,certified:rows.length*10,summary,effects,rows,limitations:'Computed pair labels on recorded-derived map; sampled with replacement; fixed exposed MIT third-floor tasks, not blind confirmation; no timing, physical trials, native PyTorch or architecture-superiority claim.'};
}
const args=process.argv.slice(2);if(args.length!==4)throw Error('usage: node train_real_plateau_transfer.mjs <intel.json> <mit.log> <reference.json> <csail.json>');
const pins=["3017aff0d227860e611cff1370e3d43d3d2488be","e6dc6aaceb44eaca7b628e59cfff9646ef15205b","b82db4f3a31068090cafd682236c9bada97764c6","70e4652a40b1f28e9f2f221b98655bdeafefc587"];const data=args.map((file,i)=>{const b=fs.readFileSync(file);if(crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')!==pins[i])throw Error('source identity mismatch');return b.toString('utf8');});
console.log(JSON.stringify(trainAndEval(data[0],data[1],JSON.parse(data[2]),core,createPlanner,data[3]),null,2));
