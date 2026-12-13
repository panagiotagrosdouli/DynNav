import fs from 'node:fs';
import crypto from 'node:crypto';
import * as core from './plateau_search_core.mjs';
import {createPlanner} from '../code/optimal_grid_planner.mjs';
 function reconstruct(raw,kind){
  if(kind==='json')return core.grid(raw);
  const scans={};let count=0,used=0;
  for(const line of raw.split(/\r?\n/)){
   if(kind==='mit'&&!line.startsWith('ROBOTLASER1 ')||kind==='orebro'&&!line.startsWith('FLASER '))continue;
   const a=line.trim().split(/\s+/),n=Number(a[kind==='mit'?8:1]),offset=kind==='mit'?9:2;
   if(n!==(kind==='mit'?361:181))throw Error('scan size');
   if(kind==='mit'&&(Math.abs(Number(a[2])+Math.PI/2)>1e-5||Math.abs(Number(a[3])-Math.PI)>1e-5||Math.abs(Number(a[4])-Math.PI/360)>1e-5))throw Error('scan geometry');
   const range=a.slice(offset,offset+n).map(Number),rem=kind==='mit'?Number(a[offset+n]):0,pos=offset+n+(kind==='mit'?1+rem:0);
   if(!Number.isInteger(rem)||rem<0||a.length<pos+6)throw Error('pose fields');
   const [x,y,theta]=a.slice(pos,pos+3).map(Number);
   if(![x,y,theta,...range].every(Number.isFinite))throw Error('nonfinite');
   if(count++%(kind==='mit'?3:1)===0)scans[used++]={x,y,theta,range};
  }
  if(count!==(kind==='mit'?1988:237))throw Error('scan count');
  return core.grid(JSON.stringify({map:scans}));
 }

function experiment(raw,prior,core,createPlanner,reconstruct){
 const eq=(x,y)=>{if(JSON.stringify(x)!==JSON.stringify(y))throw Error("identity mismatch");};
 let seed=81231;const rng=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};
 function sample(a,k){a=[...a];for(let i=0;i<k;i++){let j=i+Math.floor(rng()*(a.length-i));[a[i],a[j]]=[a[j],a[i]];}return a.slice(0,k);}
 function valid(m,s,t,d,q){if(q.status!=="found"||q.cost!==d||q.path.length!==d+1||q.path[0]!==s||q.path.at(-1)!==t||q.path.some((v,i)=>!m.g[v]||(i&&!m.nb(q.path[i-1]).includes(v))))throw Error("bad path");}
 const samples=[];let checks=0;
 for(let i=0;i<2;i++){
  const m=reconstruct(raw[i],"json"),ref=prior.training.sites[i];eq(m.summary,ref.map);
  const pl=createPlanner(m.w,m.h,m.g);
  for(const q of ref.queries){const F=pl.landmarkFeatures(q.s,q.t),y=q.single_landmark_log_expansions,avg=y.reduce((a,b)=>a+b,0)/y.length;for(let j=0;j<F.length;j++)samples.push({x:F[j],y:y[j]-avg});}
 }
 const D=8,H=12,mu=Array(D).fill(0),scale=Array(D).fill(0);
 for(const q of samples)for(let j=0;j<D;j++)mu[j]+=q.x[j]/samples.length;
 for(const q of samples)for(let j=0;j<D;j++)scale[j]+=(q.x[j]-mu[j])**2/samples.length;
 for(let j=0;j<D;j++)scale[j]=Math.max(.01,Math.sqrt(scale[j]));
 const norm=x=>x.map((v,j)=>(v-mu[j])/scale[j]);
 const A=Array.from({length:H},()=>Array.from({length:D+1},()=>(rng()-.5)*.2)),B=Array.from({length:H+1},()=>(rng()-.5)*.2);
 const hidden=x=>A.map(a=>Math.tanh(a[D]+x.reduce((s,v,j)=>s+v*a[j],0)));
 const out=h=>B[H]+h.reduce((s,v,i)=>s+v*B[i],0);
 const predict=x=>out(hidden(norm(x)));
 const X=samples.map(q=>({x:norm(q.x),y:q.y}));
 const mse=()=>X.reduce((s,q)=>s+(out(hidden(q.x))-q.y)**2,0)/X.length;
 const before=mse();
 for(let epoch=0;epoch<300;epoch++){
  const ga=A.map(a=>a.map(()=>0)),gb=B.map(()=>0);
  for(const {x,y} of X){const h=hidden(x),e=(out(h)-y)/X.length;gb[H]+=e;for(let i=0;i<H;i++){gb[i]+=e*h[i];const z=e*B[i]*(1-h[i]**2);ga[i][D]+=z;for(let j=0;j<D;j++)ga[i][j]+=z*x[j];}}
  for(let i=0;i<H;i++)for(let j=0;j<=D;j++)A[i][j]-=.05*(ga[i][j]+.001*A[i][j]);for(let i=0;i<=H;i++)B[i]-=.05*(gb[i]+.001*B[i]);
 }
 const after=mse();if(!Number.isFinite(after))throw Error("training");
 function greedy(U,k){const ids=[],best=U.map(()=>0);while(ids.length<k){let win=-1,v=-Infinity;for(let j=0;j<U[0].length;j++)if(!ids.includes(j)){const gain=U.reduce((s,u,i)=>s+Math.max(0,u[j]-best[i]),0);if(gain>v){v=gain;win=j;}}ids.push(win);for(let i=0;i<U.length;i++)best[i]=Math.max(best[i],U[i][win]);}return ids;}
 function utility(x){const lo=Math.min(...x),hi=Math.max(...x);return x.map(v=>hi===lo?0:(v-lo)/(hi-lo));}
 const sites=[];
 for(let i=0;i<2;i++){
  const m=reconstruct(raw[i+2],i?"orebro":"mit"),ref=prior.tests[i];eq(m.summary,ref.map);
  const full=createPlanner(m.w,m.h,m.g,{landmarkStorage:"adaptive"}),ids=full.landmarkIds;
  if(ids.length!==16||new Set(full.metadata.landmarkWidths).size!==1)throw Error("matched table widths required");
  const forbidden=new Set(ref.rows.flatMap(q=>[q.s,q.t])),available=m.largest.filter(v=>!forbidden.has(v)),cal=[],U={gap:[],neural:[],search:[]};
  for(const t of sample(available,24)){
   const d=m.bfs(t).d,s=sample(available.filter(s=>d[s]>=20),1)[0],F=full.landmarkFeatures(s,t);
   const costs=ids.map((_,j)=>{const q=full.plan(s,t,{mode:"euclidean",landmarkIndices:[j]});valid(m,s,t,d[s],q);checks++;return Math.log(q.expanded);});
   U.gap.push(utility(F.map(x=>x[0])));U.neural.push(utility(F.map(x=>-predict(x))));U.search.push(utility(costs.map(x=>-x)));
   cal.push({s,t,cost:d[s]});
  }
  const random=sample(ids.map((_,i)=>i),16);
  const methods={full16:full},selected={full16:ids};
  for(const k of [4,8]){
   const choices={fps:ids.map((_,j)=>j).slice(0,k),random:random.slice(0,k),gap:greedy(U.gap,k),neural:greedy(U.neural,k),search:greedy(U.search,k)};
   for(const [name,ix] of Object.entries(choices)){const key=name+k,chosen=ix.map(j=>ids[j]);selected[key]=chosen;methods[key]=createPlanner(m.w,m.h,m.g,{landmarkStorage:"adaptive",landmarkCells:chosen});eq(methods[key].landmarkIds,chosen);if(methods[key].metadata.landmarkBytes!==full.metadata.landmarkBytes*k/16)throw Error("budget mismatch");}
  }
  const rows=[];
  for(const q of ref.rows){const exact=m.bfs(q.t).d[q.s];eq(exact,q.cost);const row={s:q.s,t:q.t,cost:exact,expanded:{}};
   for(const [name,pl] of Object.entries(methods)){const result=pl.plan(q.s,q.t,{mode:"euclidean"});valid(m,q.s,q.t,exact,result);checks++;row.expanded[name]=result.expanded;
    if(name==="full16")eq(result.expanded,q.methods.full16.expanded);
   }rows.push(row);
  }
  const summary=Object.keys(methods).map(name=>({name,bytes:methods[name].metadata.landmarkBytes,mean_expansions:rows.reduce((s,q)=>s+q.expanded[name],0)/rows.length,landmark_cells:selected[name]}));
  sites.push({site:ref.site,map:m.summary,calibration:cal,queries:rows.length,summary,rows});
 }
 return {status:"executed_isolated_js",training:{seed:81231,labels:samples.length,epochs:300,hidden:H,initial_mse:before,final_mse:after,mean:mu,scale,A,B},checks,sites,limitations:"Exposed maps, previous training labels reused, newly trained MLP; calibration goals and starts exclude all test endpoints. Same selected landmark set for all queries. Matched retained table bytes only; candidate tables, model and calibration offline, not peak RAM; no native timing, physical trials, or reproduction of AAC/CDH."};
}
const pins=["3017aff0d227860e611cff1370e3d43d3d2488be","70e4652a40b1f28e9f2f221b98655bdeafefc587","e6dc6aaceb44eaca7b628e59cfff9646ef15205b","377161a5cec7cdb59786646d859eb4b49c02c2fa","17b893e9675750654b26f4024d4ba832e842bb05"];
const args=process.argv.slice(2);if(args.length!==5)throw Error('usage: node eval_neural_memory_budget.mjs intel.json csail.json mit.log orebro.log learned_landmark_selection.json');
const data=args.map((file,i)=>{const b=fs.readFileSync(file);if(crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')!==pins[i])throw Error('blob mismatch '+i);return b.toString('utf8');});
console.log(JSON.stringify(experiment(data.slice(0,4),JSON.parse(data[4]),core,createPlanner,reconstruct),null,2));
