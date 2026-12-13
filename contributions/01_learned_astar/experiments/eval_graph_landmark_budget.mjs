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


function graph(m,ids,kind){
 const ds=kind==="geodesic"?ids.map(u=>m.bfs(u).d):null;
 return ids.map((u,i)=>{
  const neighbors=ids.map((v,j)=>({j,d:ds?ds[i][v]:Math.hypot(u%m.w-v%m.w,Math.floor(u/m.w)-Math.floor(v/m.w))})).filter(x=>x.j!==i).sort((a,b)=>a.d-b.d||ids[a.j]-ids[b.j]).slice(0,4);
  if(neighbors.some(x=>x.d<=0||!Number.isFinite(x.d)))throw Error("invalid graph");
  const sum=neighbors.reduce((s,x)=>s+1/x.d,0);
  return ids.map((_,j)=>{const a=neighbors.find(x=>x.j===j);return a?1/a.d/sum:0;});
 });
}

function features(F,W){
 return F.map((x,i)=>[...x,...x.map((_,k)=>F.reduce((s,v,j)=>s+W[i][j]*v[k],0))]);
}

function fit(samples,seed){
 const D=samples[0].x.length,H=12;
 let state=seed;const rng=()=>{state=(Math.imul(state,1664525)+1013904223)>>>0;return state/4294967296;};
 const mean=Array(D).fill(0),scale=Array(D).fill(0);
 for(const q of samples)for(let j=0;j<D;j++)mean[j]+=q.x[j]/samples.length;
 for(const q of samples)for(let j=0;j<D;j++)scale[j]+=(q.x[j]-mean[j])**2/samples.length;
 for(let j=0;j<D;j++)scale[j]=Math.max(.01,Math.sqrt(scale[j]));
 const norm=x=>x.map((v,j)=>(v-mean[j])/scale[j]);
 const A=Array.from({length:H},()=>Array.from({length:D+1},()=>(rng()-.5)*.2)),B=Array.from({length:H+1},()=>(rng()-.5)*.2);
 const hidden=x=>A.map(a=>Math.tanh(a[D]+x.reduce((s,v,j)=>s+v*a[j],0)));
 const out=h=>B[H]+h.reduce((s,v,i)=>s+v*B[i],0);
 const X=samples.map(q=>({x:norm(q.x),y:q.y}));
 const mse=()=>X.reduce((s,q)=>s+(out(hidden(q.x))-q.y)**2,0)/X.length;
 const initial=mse();
 for(let epoch=0;epoch<300;epoch++){
  const ga=A.map(a=>a.map(()=>0)),gb=B.map(()=>0);
  for(const {x,y} of X){const h=hidden(x),e=(out(h)-y)/X.length;gb[H]+=e;for(let i=0;i<H;i++){gb[i]+=e*h[i];const z=e*B[i]*(1-h[i]**2);ga[i][D]+=z;for(let j=0;j<D;j++)ga[i][j]+=z*x[j];}}
  for(let i=0;i<H;i++)for(let j=0;j<=D;j++)A[i][j]-=.05*(ga[i][j]+.001*A[i][j]);for(let i=0;i<=H;i++)B[i]-=.05*(gb[i]+.001*B[i]);
 }
 const final=mse();if(!Number.isFinite(final))throw Error("nonfinite training");
 return {seed,initial,final,mean,scale,A,B};
}

function predict(model,x){const {mean,scale,A,B}=model,D=mean.length,H=A.length;const z=x.map((v,j)=>(v-mean[j])/scale[j]),h=A.map(a=>Math.tanh(a[D]+z.reduce((s,v,j)=>s+v*a[j],0)));return B[H]+h.reduce((s,v,i)=>s+v*B[i],0);}

function greedy(U,k){const ids=[],best=U.map(()=>0);while(ids.length<k){let win=-1,v=-Infinity;for(let j=0;j<U[0].length;j++)if(!ids.includes(j)){const gain=U.reduce((s,u,i)=>s+Math.max(0,u[j]-best[i]),0);if(gain>v){v=gain;win=j;}}ids.push(win);for(let i=0;i<U.length;i++)best[i]=Math.max(best[i],U[i][win]);}return ids;}

function utility(x){const lo=Math.min(...x),hi=Math.max(...x);return x.map(v=>hi===lo?0:(v-lo)/(hi-lo));}

function experiment(raw,prior,memory,core,createPlanner,reconstruct){
 const eq=(x,y)=>{if(JSON.stringify(x)!==JSON.stringify(y))throw Error("identity mismatch");};
 const kinds=["local","euclidean","geodesic"],samples=Object.fromEntries(kinds.map(k=>[k,[]]));
 const allFeatures=(m,pl)=>{const W={euclidean:graph(m,pl.landmarkIds,"euclidean"),geodesic:graph(m,pl.landmarkIds,"geodesic")};return (s,t)=>{const F=pl.landmarkFeatures(s,t);return {local:F,euclidean:features(F,W.euclidean),geodesic:features(F,W.geodesic)};};};
 for(let i=0;i<2;i++){
  const m=reconstruct(raw[i],"json"),ref=prior.training.sites[i];eq(m.summary,ref.map);
  const pl=createPlanner(m.w,m.h,m.g),get=allFeatures(m,pl);
  for(const q of ref.queries){const F=get(q.s,q.t),y=q.single_landmark_log_expansions,avg=y.reduce((a,b)=>a+b,0)/y.length;for(const k of kinds)for(let j=0;j<y.length;j++)samples[k].push({x:F[k][j],y:y[j]-avg});}
 }
 const seeds=[81231,81232,81233],models=Object.fromEntries(kinds.map(k=>[k,seeds.map(seed=>fit(samples[k],seed))]));
 let checks=0;const sites=[];
 for(let i=0;i<2;i++){
  const m=reconstruct(raw[i+2],i?"orebro":"mit"),ref=memory.sites[i];eq(m.summary,ref.map);
  const pl=createPlanner(m.w,m.h,m.g,{landmarkStorage:"adaptive"}),ids=pl.landmarkIds,get=allFeatures(m,pl);
  const U=Object.fromEntries(kinds.map(k=>[k,[]]));
  const forbidden=new Set(ref.rows.flatMap(q=>[q.s,q.t]));
  for(const q of ref.calibration){if(forbidden.has(q.s)||forbidden.has(q.t))throw Error("calibration leakage");const F=get(q.s,q.t);for(const k of kinds)U[k].push(utility(F[k].map(x=>-models[k].reduce((s,w)=>s+predict(w,x)/models[k].length,0))));}
  const methods={},selected={};
  for(const budget of [4,8])for(const k of kinds){
   const key=k+budget,chosen=greedy(U[k],budget).map(j=>ids[j]);selected[key]=chosen;methods[key]=createPlanner(m.w,m.h,m.g,{landmarkStorage:"adaptive",landmarkCells:chosen});
   if(methods[key].metadata.landmarkBytes!==pl.metadata.landmarkBytes*budget/16)throw Error("memory mismatch");
  }
  const rows=[];
  for(const q of ref.rows){const exact=m.bfs(q.t).d[q.s];eq(exact,q.cost);const row={s:q.s,t:q.t,cost:exact,expanded:{...q.expanded}};
   for(const [name,planner] of Object.entries(methods)){const result=planner.plan(q.s,q.t,{mode:"euclidean"});if(result.status!=="found"||result.cost!==exact||result.path.length!==exact+1||result.path[0]!==q.s||result.path.at(-1)!==q.t||result.path.some((v,i)=>!m.g[v]||(i&&!m.nb(result.path[i-1]).includes(v))))throw Error("path error");checks++;row.expanded[name]=result.expanded;}
   rows.push(row);
  }
  const summary=Object.keys(rows[0].expanded).map(name=>({name,bytes:methods[name]?.metadata.landmarkBytes??ref.summary.find(x=>x.name===name).bytes,mean_expansions:rows.reduce((s,q)=>s+q.expanded[name],0)/rows.length,landmark_cells:selected[name]??ref.summary.find(x=>x.name===name).landmark_cells}));
  sites.push({site:ref.site,map:m.summary,calibration:ref.calibration,queries:rows.length,summary,rows});
 }
 return {status:"executed_isolated_js",training:{seeds,epochs:300,labelsPerModel:samples.local.length,models},checks,sites,limitations:"Landmark-level 4-nearest-neighbor graph, not full occupancy-grid GNN. Fixed inverse-distance aggregation followed by learned shared nonlinear head. Three-seed ensemble per method. Prior baselines retained, not rerun here. Exposed maps and prior labels, no new independent data, native time, physical experiments or AAC reproduction. Matched resident landmark table bytes only."};
}

function regression(){
 const ids=[0,1,2,3,4],m={w:5,bfs:u=>({d:ids.map(v=>Math.abs(u-v))})};
 const F=ids.map(i=>[i,i*i]),W=graph(m,ids,"geodesic"),Z=features(F,W);
 for(let i=0;i<ids.length;i++){if(Math.abs(W[i].reduce((s,v)=>s+v,0)-1)>1e-12||W[i][i]!==0)throw Error("normalization");if(Z[i][0]!==F[i][0])throw Error("self feature");}
 const perm=[3,0,4,1,2],W2=graph(m,perm,"geodesic"),Z2=features(perm.map(i=>F[i]),W2);
 for(let i=0;i<ids.length;i++)for(let j=0;j<Z[0].length;j++)if(Math.abs(Z2[i][j]-Z[perm[i]][j])>1e-12)throw Error("permutation");
 return {graphRows:ids.length,permutationFeatureChecks:ids.length*Z[0].length};
}
const pins=["3017aff0d227860e611cff1370e3d43d3d2488be","70e4652a40b1f28e9f2f221b98655bdeafefc587","e6dc6aaceb44eaca7b628e59cfff9646ef15205b","377161a5cec7cdb59786646d859eb4b49c02c2fa","17b893e9675750654b26f4024d4ba832e842bb05","6ae4baea16ff9af0f177cfebfd93041987bcceb3"];
const args=process.argv.slice(2);if(args.length===1&&args[0]==='--self-test'){console.log(JSON.stringify(regression(),null,2));}else{
if(args.length!==6)throw Error('usage: node eval_graph_landmark_budget.mjs intel.json csail.json mit.log orebro.log learned_landmark_selection.json neural_memory_budget.json');
const data=args.map((file,i)=>{const b=fs.readFileSync(file);if(crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')!==pins[i])throw Error('blob mismatch '+i);return b.toString('utf8');});
const report=experiment(data.slice(0,4),JSON.parse(data[4]),JSON.parse(data[5]),core,createPlanner,reconstruct);report.graphRegression=regression();console.log(JSON.stringify(report,null,2));}
