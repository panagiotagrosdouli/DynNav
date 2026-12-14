// C03 general spatial CVaR planner. See docs/GENERAL_ROBUST_CVAR_2026-12-14.md.
function spatialCVaR(values,alpha){
 if(!Number.isFinite(alpha)||alpha<0||alpha>=1||!Array.isArray(values)||values.some(v=>!Number.isFinite(v)||v<0||v>1))throw Error("Invalid CVaR input");
 if(!values.length)return 0;
 const a=[...values].sort((a,b)=>b-a),m=(1-alpha)*a.length,k=Math.floor(m);
 return (a.slice(0,k).reduce((s,v)=>s+v,0)+(m-k)*(a[k]??0))/m;
}
function makeGrid(cells){
 if(!Array.isArray(cells)||!cells.length)throw Error("Empty grid");
 const ids=new Map(),upper=[],lower=[];
 for(const [i,c] of cells.entries()){
  if(!Number.isSafeInteger(c.x)||!Number.isSafeInteger(c.y)||!Number.isFinite(c.lo)||!Number.isFinite(c.hi)||c.lo<0||c.hi>1||c.lo>c.hi)throw Error("Invalid cell");
  const key=`${c.x},${c.y}`;if(ids.has(key))throw Error("Duplicate cell");
  ids.set(key,i);upper.push(c.hi);lower.push(c.lo);
 }
 const nb=cells.map(({x,y})=>[[x-1,y],[x+1,y],[x,y-1],[x,y+1]].map(([a,b])=>ids.get(`${a},${b}`)).filter(v=>v!==undefined));
 return {ids,nb,upper,lower};
}
function planCVaR(cells,start,goal,{lambda=10,alpha=.9,maxLayerStates=200000,maxThresholdRuns=10000}={}){
 const tol=1e-8;
 if(!Number.isFinite(lambda)||lambda<0||!Number.isFinite(alpha)||alpha<0||alpha>=1||!Number.isSafeInteger(maxLayerStates)||maxLayerStates<1||!Number.isSafeInteger(maxThresholdRuns)||maxThresholdRuns<1)throw Error("Invalid planner configuration");
 const {ids,nb,upper:risk}=makeGrid(cells),n=cells.length,s=ids.get(start),g=ids.get(goal);
 if(s===undefined||g===undefined)throw Error("Endpoint is not traversable");
 const encode=p=>p.map(i=>`${cells[i].x},${cells[i].y}`);
 if(s===g)return {status:"certified_within_1e-8",lower:0,upper:0,path:[start],lengths:0,layerStates:0,thresholdRuns:0,relaxedNonSimple:0};
 function bfs(root){const d=new Int32Array(n).fill(-1),pred=new Int32Array(n).fill(-1),q=[root];d[root]=0;for(let i=0;i<q.length;i++)for(const v of nb[q[i]])if(d[v]<0){d[v]=d[q[i]]+1;pred[v]=q[i];q.push(v)}return {d,pred}}
 const {d:ds,pred}=bfs(s),{d:dg}=bfs(g),d=ds[g];
 if(d<0)return {status:"unreachable",lower:null,upper:null,path:null,lengths:0,layerStates:0,thresholdRuns:0,relaxedNonSimple:0};
 const minRisk=risk.reduce((a,v,i)=>ds[i]>=0?Math.min(a,v):a,Infinity);
 if(!Number.isFinite(d+lambda))throw Error("Objective overflow");
 let best=[];for(let v=g;v!==s;v=pred[v])best.push(v);best.reverse();
 const value=p=>p.length+lambda*spatialCVaR(p.map(i=>risk[i]),alpha);
 let incumbent=value(best),bound=Infinity,lengths=0,layerStates=0,thresholdRuns=0,relaxedNonSimple=0,budget=false;
 if(lambda===0)return {status:"certified_within_1e-8",lower:d,upper:d,path:encode([s,...best]),lengths:0,layerStates:0,thresholdRuns:0,relaxedNonSimple:0};
 for(let L=d;L<=n-1;L+=2){
  const basic=L+lambda*minRisk;
  if(basic>=incumbent)break;
  // Bound allocation before creating large layer arrays.
  if(L+1>maxLayerStates-layerStates){budget=true;bound=Math.min(bound,basic);break}
  const layers=Array.from({length:L+1},()=>[]);
  let states=0,overflow=false;
  outer:for(let v=0;v<n;v++)if(ds[v]>=0&&dg[v]>=0)for(let k=ds[v];k<=L-dg[v];k+=2){
   if(++states>maxLayerStates-layerStates){overflow=true;break outer}
   layers[k].push(v);
  }
  if(overflow){budget=true;bound=Math.min(bound,basic);break}
  const positions=layers.map(a=>new Map(a.map((v,i)=>[v,i])));
  const links=layers.slice(1).map((a,i)=>a.map(v=>nb[v].map(u=>positions[i].get(u)).filter(x=>x!==undefined)));
  const etas=[...new Set(layers.slice(1).flat().map(i=>risk[i]))].sort((a,b)=>a-b);
  if(etas.length+1>maxThresholdRuns-thresholdRuns){budget=true;bound=Math.min(bound,basic);break}
  layerStates+=states;lengths++;
  function run(eta,trace){
   let prev=new Float64Array(layers[0].length).fill(Infinity);prev[positions[0].get(s)]=0;
   const parents=[];
   for(let k=1;k<=L;k++){
    const cur=new Float64Array(layers[k].length).fill(Infinity),par=trace?new Int32Array(cur.length).fill(-1):null;
    for(let j=0;j<cur.length;j++){
     let best=Infinity,idx=-1;
     for(const i of links[k-1][j])if(prev[i]<best){best=prev[i];idx=i}
     cur[j]=best+Math.max(0,risk[layers[k][j]]-eta);if(par)par[j]=idx;
    }
    if(par)parents.push(par);prev=cur;
   }
   let j=positions[L].get(g);const score=eta+prev[j]/((1-alpha)*L);
   if(!trace)return {score};
   const path=[];for(let k=L;k>=1;k--){path.push(layers[k][j]);j=parents[k-1][j];if(j<0)throw Error("Broken DP trace")}
   return {score,path:path.reverse()};
  }
  let bestEta=null,score=Infinity;
  for(const eta of etas){
   if(eta>score)break;
   const v=run(eta,false).score;thresholdRuns++;
   if(v<score){score=v;bestEta=eta}
  }
  if(bestEta===null||!Number.isFinite(score))throw Error("No fixed-length walk");
  const path=run(bestEta,true).path;thresholdRuns++;
  const relaxed=L+lambda*score,actual=value(path);
  if(Math.abs(actual-relaxed)>tol*Math.max(1,Math.abs(actual)))throw Error("DP objective mismatch");
  bound=Math.min(bound,relaxed);
  if(new Set([s,...path]).size!==L+1){relaxedNonSimple++;continue}
  if(path.at(-1)!==g||path.some((v,i)=>!nb[i?path[i-1]:s].includes(v)))throw Error("Infeasible path");
  if(actual<incumbent){incumbent=actual;best=path}
 }
 const lower=Math.min(incumbent,bound);
 return {status:incumbent-lower<=tol?"certified_within_1e-8":budget?"budget_gap":"relaxation_gap",lower,upper:incumbent,path:encode([s,...best]),lengths,layerStates,thresholdRuns,relaxedNonSimple,budget};
}
export {spatialCVaR, makeGrid, planCVaR};
