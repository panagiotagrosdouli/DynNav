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



function generator(seed){return ()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};}

function candidates(k,count,rng,extra=[]){
 const set=new Map(),add=a=>{a=[...a].sort((a,b)=>a-b);if(a.length!==k||new Set(a).size!==k||a.some(i=>i<0||i>=16))throw Error("subset");set.set(a.join(","),a);};
 add(Array.from({length:k},(_,i)=>i));for(const a of extra)add(a);
 while(set.size<count){let a=Array.from({length:16},(_,i)=>i);for(let i=0;i<k;i++){let j=i+Math.floor(rng()*(16-i));[a[i],a[j]]=[a[j],a[i]];}add(a.slice(0,k));}
 return [...set.values()];
}

function distances(m,ids){return ids.map(u=>{const d=m.bfs(u).d;return ids.map(v=>d[v]);});}

function tokens(F,D,S){
 const maxD=Math.max(1,...D.flat());
 return S.map(i=>{
 const others=S.filter(j=>j!==i),sep=others.map(j=>D[i][j]/maxD);
 const gain=F[i][0]-Math.max(...others.map(j=>F[j][0]));
 return [...F[i],Math.min(...sep),sep.reduce((a,b)=>a+b,0)/sep.length,gain,S.length/16];
 });
}

function initModel(data,seed,att){
 const D=data[0].x[0].length,H=12,rng=generator(seed),mean=Array(D).fill(0),scale=Array(D).fill(0);
 let count=0;for(const q of data)for(const x of q.x){count++;for(let j=0;j<D;j++)mean[j]+=x[j];}
 for(let j=0;j<D;j++)mean[j]/=count;
 for(const q of data)for(const x of q.x)for(let j=0;j<D;j++)scale[j]+=(x[j]-mean[j])**2/count;
 for(let j=0;j<D;j++)scale[j]=Math.max(.01,Math.sqrt(scale[j]));
 const A=Array.from({length:H},()=>Array.from({length:D+1},()=>(rng()-.5)*.2)),B=Array.from({length:H+1},()=>(rng()-.5)*.2);
 return {mean,scale,A,B,a:Array(D).fill(0),att,seed};
}

function forward(model,X){
 const {A,B,a,att}=model,D=a.length,H=A.length;
 const l=X.map(x=>att?x.reduce((s,v,j)=>s+v*a[j],0):0),max=Math.max(...l),w=l.map(v=>Math.exp(v-max)),sum=w.reduce((s,v)=>s+v,0);for(let i=0;i<w.length;i++)w[i]/=sum;
 const z=Array.from({length:D},(_,j)=>X.reduce((s,x,i)=>s+w[i]*x[j],0));
 const h=A.map(row=>Math.tanh(row[D]+z.reduce((s,v,j)=>s+v*row[j],0)));
 return {w,z,h,p:B[H]+h.reduce((s,v,i)=>s+v*B[i],0)};
}

function normalize(model,X){return X.map(x=>x.map((v,j)=>(v-model.mean[j])/model.scale[j]));}

function fit(data,seed,att){
 const model=initModel(data,seed,att),{A,B,a}=model,D=a.length,H=A.length;
 const samples=data.map(q=>({x:normalize(model,q.x),y:q.y}));
 const mse=()=>samples.reduce((s,q)=>s+(forward(model,q.x).p-q.y)**2,0)/samples.length;
 const initial=mse();
 for(let epoch=0;epoch<240;epoch++){
  const ga=A.map(row=>row.map(()=>0)),gb=B.map(()=>0),gw=a.map(()=>0);
  for(const {x,y} of samples){
   const {w,z,h,p}=forward(model,x),e=(p-y)/samples.length,dz=Array(D).fill(0);gb[H]+=e;
   for(let i=0;i<H;i++){gb[i]+=e*h[i];const d=e*B[i]*(1-h[i]**2);ga[i][D]+=d;for(let j=0;j<D;j++){ga[i][j]+=d*z[j];dz[j]+=d*A[i][j];}}
   if(att)for(let i=0;i<x.length;i++){const dl=w[i]*x[i].reduce((s,v,j)=>s+dz[j]*(v-z[j]),0);for(let j=0;j<D;j++)gw[j]+=dl*x[i][j];}
  }
  for(let i=0;i<H;i++)for(let j=0;j<=D;j++)A[i][j]-=.04*(ga[i][j]+.001*A[i][j]);
  for(let i=0;i<=H;i++)B[i]-=.04*(gb[i]+.001*B[i]);
  if(att)for(let j=0;j<D;j++)a[j]-=.04*(gw[j]+.001*a[j]);
 }
 const final=mse();if(!Number.isFinite(final))throw Error("training nonfinite");
 return {...model,initial,final};
}

function experiment(raw,prior,previous,createPlanner,reconstruct){
 const eq=(x,y)=>{if(JSON.stringify(x)!==JSON.stringify(y))throw Error("identity mismatch");};
 function valid(m,s,t,d,q){if(q.status!=="found"||q.cost!==d||q.path.length!==d+1||q.path[0]!==s||q.path.at(-1)!==t||q.path.some((v,i)=>!m.g[v]||(i&&!m.nb(q.path[i-1]).includes(v))))throw Error("bad path");}
 const rng=generator(260413),data=[],trainingRows=[];let trainChecks=0,calChecks=0,testChecks=0;
 for(let i=0;i<2;i++){
  const m=reconstruct(raw[i],"json"),ref=prior.training.sites[i];eq(m.summary,ref.map);
  const pl=createPlanner(m.w,m.h,m.g),D=distances(m,pl.landmarkIds);
  for(const q of ref.queries){const exact=m.bfs(q.t).d[q.s];eq(exact,q.cost);const F=pl.landmarkFeatures(q.s,q.t);
   for(const k of [4,8])for(const S of candidates(k,10,rng)){
    const a=pl.plan(q.s,q.t,{mode:"euclidean",landmarkIndices:S});valid(m,q.s,q.t,exact,a);trainChecks++;
    const y=Math.log(a.expanded/(exact+1));data.push({x:tokens(F,D,S),y});trainingRows.push({site:ref.name,s:q.s,t:q.t,k,subset:S,expanded:a.expanded,cost:exact,y});
   }
  }
 }
 const seeds=[81231,81232,81233],models={mean:seeds.map(s=>fit(data,s,false)),attention:seeds.map(s=>fit(data,s,true))};
 const sites=[];
 for(let i=0;i<2;i++){
  const m=reconstruct(raw[i+2],i?"orebro":"mit"),ref=previous.sites[i];eq(m.summary,ref.map);
  const full=createPlanner(m.w,m.h,m.g,{landmarkStorage:"adaptive"}),ids=full.landmarkIds,D=distances(m,ids);
  const forbidden=new Set(ref.rows.flatMap(q=>[q.s,q.t])),cal=ref.calibration.map(q=>{if(forbidden.has(q.s)||forbidden.has(q.t))throw Error("leak");const exact=m.bfs(q.t).d[q.s];eq(exact,q.cost);return {...q,F:full.landmarkFeatures(q.s,q.t)};});
  const methods={},selected={},candidateAudit=[];
  for(const k of [4,8]){
   const extras=ref.summary.filter(x=>x.landmark_cells.length===k).map(x=>x.landmark_cells.map(v=>ids.indexOf(v)));
   const pool=candidates(k,24,rng,extras);
   const audit=pool.map(S=>{
    let mean=0,attention=0,gap=0,actual=0;
    for(const q of cal){const X=tokens(q.F,D,S);
     for(const name of ["mean","attention"]){const pred=models[name].reduce((s,w)=>s+forward(w,normalize(w,X)).p/models[name].length,0);if(name==="mean")mean+=pred;else attention+=pred;}
     gap+=Math.max(...S.map(j=>q.F[j][0]));
     const a=full.plan(q.s,q.t,{mode:"euclidean",landmarkIndices:S});valid(m,q.s,q.t,q.cost,a);calChecks++;actual+=a.expanded;
    }
    return {S,mean,attention,gap,actual};
   });
   for(const name of ["mean","attention","maxgap","direct"]){
    const metric={mean:"mean",attention:"attention",maxgap:"gap",direct:"actual"}[name];
    const win=[...audit].sort((a,b)=>(name==="maxgap"?b[metric]-a[metric]:a[metric]-b[metric]))[0];
    const key=name+k,chosen=win.S.map(j=>ids[j]);selected[key]=chosen;methods[key]=createPlanner(m.w,m.h,m.g,{landmarkStorage:"adaptive",landmarkCells:chosen});
    if(methods[key].metadata.landmarkBytes!==full.metadata.landmarkBytes*k/16)throw Error("budget mismatch");
   }
   candidateAudit.push({k,candidates:audit});
  }
  const rows=[];
  for(const q of ref.rows){const exact=m.bfs(q.t).d[q.s];eq(exact,q.cost);const row={s:q.s,t:q.t,cost:exact,expanded:{...q.expanded}};
   for(const [name,pl] of Object.entries(methods)){const a=pl.plan(q.s,q.t,{mode:"euclidean"});valid(m,q.s,q.t,exact,a);testChecks++;row.expanded[name]=a.expanded;}
   rows.push(row);
  }
  const summary=Object.keys(rows[0].expanded).map(name=>({name,bytes:methods[name]?.metadata.landmarkBytes??ref.summary.find(x=>x.name===name).bytes,mean_expansions:rows.reduce((s,q)=>s+q.expanded[name],0)/rows.length,landmark_cells:selected[name]??ref.summary.find(x=>x.name===name).landmark_cells}));
  sites.push({site:ref.site,map:m.summary,calibration:ref.calibration,queries:rows.length,summary,rows,candidateAudit});
 }
 return {status:"executed_isolated_js",training:{seeds,epochs:240,labels:data.length,models,rows:trainingRows},checks:{train:trainChecks,calibration:calChecks,test:testChecks,total:trainChecks+calChecks+testChecks},sites,limitations:"Trainable single-head attention pooling, not full Transformer or CNN. Subset token features include pairwise geodesic separation and relative gap. Candidate pool 24 per budget includes prior calibration-selected subsets and random candidates; no test labels used for selection. Direct calibration baseline evaluates actual search on same pool. Same exposed maps and previous test rows, prior baseline results retained, not rerun. No independent site, physical trials, native timing or AAC reproduction. Matched retained table bytes only."};
}

function regression(){
 const X=[[1,2,3],[-1,0,2],[0,2,1]],m={A:[[.1,.2,.3,.4],[-.2,.3,.2,0]],B:[.4,.7,.1],a:[.2,-.1,.3],att:true};
 const f=forward(m,X),g=forward(m,[X[2],X[0],X[1]]);
 if(Math.abs(f.p-g.p)>1e-12||Math.abs(f.w.reduce((s,v)=>s+v,0)-1)>1e-12)throw Error("attention invariant");
 const D=[[0,2,3],[2,0,4],[3,4,0]],F=X.map(x=>[...x,0,0,0,0,0]),a=tokens(F,D,[0,1,2]),b=tokens(F,D,[2,0,1]);
 if(JSON.stringify(a[0])!==JSON.stringify(b[1]))throw Error("token order");
 return {attentionPermutation:true,attentionNormalization:true,tokenPermutation:true};
}
const pins=["3017aff0d227860e611cff1370e3d43d3d2488be","70e4652a40b1f28e9f2f221b98655bdeafefc587","e6dc6aaceb44eaca7b628e59cfff9646ef15205b","377161a5cec7cdb59786646d859eb4b49c02c2fa","17b893e9675750654b26f4024d4ba832e842bb05","7d13ec0e72b5de88764ac999492a7d9d59222543"];
const args=process.argv.slice(2);if(args.length===1&&args[0]==='--self-test'){console.log(JSON.stringify(regression(),null,2));}else{
if(args.length!==6)throw Error('usage: node eval_attention_subset_budget.mjs intel.json csail.json mit.log orebro.log learned_landmark_selection.json graph_landmark_budget.json');
const data=args.map((file,i)=>{const b=fs.readFileSync(file);if(crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')!==pins[i])throw Error('blob mismatch '+i);return b.toString('utf8');});
const report=experiment(data.slice(0,4),JSON.parse(data[4]),JSON.parse(data[5]),createPlanner,reconstruct);report.regression=regression();console.log(JSON.stringify(report,null,2));}
