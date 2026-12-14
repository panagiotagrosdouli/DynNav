// C03 fixed-length CVaR shortest-walk relaxation and feasible simple-path certificates.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
function evaluate(raw, site) {
 const scans=Object.entries(JSON.parse(raw).map).map(([t,s])=>({...s,t:+t})).sort((a,b)=>a.t-b.t);
 if(scans.length!==site.scans)throw Error("scan count mismatch");
 const prior=new Map();
 for(const s of scans.slice(0,Math.floor(scans.length/2))){
  const obs=new Map();let x=Math.floor(s.x/.25),y=Math.floor(s.y/.25);
  for(let i=0;i<s.range.length;i+=2){const r=s.range[i];if(r<=.05)continue;const a=s.theta-Math.PI/2+Math.PI*i/(s.range.length-1),d=Math.min(r,8),X=Math.floor((s.x+d*Math.cos(a))/.25),Y=Math.floor((s.y+d*Math.sin(a))/.25);let u=x,v=y,dx=Math.abs(X-u),dy=-Math.abs(Y-v),sx=u<X?1:-1,sy=v<Y?1:-1,e=dx+dy;while(true){const k=u+","+v,last=u===X&&v===Y,hit=+(last&&r<8);if(hit||!obs.has(k))obs.set(k,hit);if(last)break;const ee=2*e;if(ee>=dy){e+=dy;u+=sx}if(ee<=dx){e+=dx;v+=sy}}}
  for(const [k,h] of obs){const z=prior.get(k)||[0,0];z[h]++;prior.set(k,z)}
 }
 const free=[...prior].filter(([k,z])=>z[0]+z[1]>=3&&(z[1]+1)/(z[0]+z[1]+2)<=.35);
 if(free.length!==site.eligible_free_cells)throw Error("map count mismatch");
 const keys=free.map(([k])=>k),risk=free.map(([k,z])=>(z[1]+1)/(z[0]+z[1]+2)),ids=new Map(keys.map((k,i)=>[k,i])),N=keys.length,minRisk=Math.min(...risk),nb=keys.map(k=>{const [x,y]=k.split(",").map(Number);return [[x+1,y],[x-1,y],[x,y+1],[x,y-1]].map(a=>ids.get(a.join(","))).filter(a=>a!==undefined)});
 function bfs(s){let d=new Int32Array(N);d.fill(-1);d[s]=0;let q=[s];for(let i=0;i<q.length;i++)for(let v of nb[q[i]])if(d[v]<0){d[v]=d[q[i]]+1;q.push(v)}return d}
 function cvar(p){const a=p.map(i=>risk[i]).sort((a,b)=>b-a),m=.1*a.length,k=Math.floor(m);return (a.slice(0,k).reduce((s,v)=>s+v,0)+(m-k)*(a[k]??0))/m}
 function layered(s,g,ds,dg,L){
  const layers=Array.from({length:L+1},()=>[]);
  for(let v=0;v<N;v++)if(ds[v]>=0&&dg[v]>=0)for(let i=ds[v];i<=L-dg[v];i+=2)layers[i].push(v);
  const pos=layers.map(a=>new Map(a.map((v,i)=>[v,i])));
  const links=layers.slice(1).map((a,i)=>a.map(v=>nb[v].map(u=>pos[i].get(u)).filter(x=>x!==undefined)));
  const etas=[...new Set(layers.slice(1).flat().map(i=>risk[i]))].sort((a,b)=>a-b);
  function run(eta,trace){let prev=new Float64Array(layers[0].length);prev.fill(Infinity);prev[pos[0].get(s)]=0;let parents=[];
   for(let i=1;i<=L;i++){const cur=new Float64Array(layers[i].length);cur.fill(Infinity);const par=trace?new Int32Array(cur.length).fill(-1):null;
    for(let j=0;j<cur.length;j++){let best=Infinity,idx=-1;for(const k of links[i-1][j])if(prev[k]<best){best=prev[k];idx=k}cur[j]=best+Math.max(0,risk[layers[i][j]]-eta);if(par)par[j]=idx}
    if(par)parents.push(par);prev=cur;
   }
   let j=pos[L].get(g),value=eta+prev[j]/(.1*L);if(!trace)return {value};let p=[];for(let i=L;i>=1;i--){p.push(layers[i][j]);j=parents[i-1][j];if(j<0)throw Error("bad reconstruction")}p.reverse();return {value,p};
  }
  let best=Infinity,etaBest=null;for(const eta of etas){if(eta>best+1e-12)break;let {value}=run(eta,false);if(value<best){best=value;etaBest=eta}}
  const {p}=run(etaBest,true);const actual=cvar(p);if(Math.abs(actual-best)>1e-8)throw Error("CVaR mismatch");
  return {lower:L+10*best,p,simple:new Set([s,...p]).size===L+1,thresholds:etas.length,states:layers.reduce((a,b)=>a+b.length,0)};
 }
 const records=[];
 for(const t of site.trials){
  const s=ids.get(t.start),g=ids.get(t.goal);if(s===undefined||g===undefined)throw Error("unknown endpoint");
  const ds=bfs(s),dg=bfs(g),d=ds[g];if((d>=0)!==Boolean(t.distance))throw Error("reachability mismatch");
  if(d<0){records.push({start:t.start,goal:t.goal,status:"blocked"});continue}
  if(d===0||d!==t.distance.steps)throw Error("distance mismatch");
  const a=layered(s,g,ds,dg,d);if(!a.simple)throw Error("shortest path not simple");let upper=a.lower,lower=a.lower,path=a.p,extra=null;
  // Bipartite grid implies lengths d+2k; d+4 exceeds d+3.5, the shortest-path upper bound.
  if(d+2+10*minRisk<=upper+1e-10){extra=layered(s,g,ds,dg,d+2);lower=Math.min(lower,extra.lower);if(extra.simple&&extra.lower<upper){upper=extra.lower;path=extra.p}}
  if(new Set([s,...path]).size!==path.length+1||path.at(-1)!==g||path.some((v,i)=>!nb[i?path[i-1]:s].includes(v)))throw Error("invalid feasible path");
  let value=path.length+10*cvar(path);if(Math.abs(value-upper)>1e-8||lower>upper+1e-8)throw Error("invalid bounds");
  records.push({start:t.start,goal:t.goal,status:upper-lower<=1e-8?"certified_within_1e-8":"relaxation_gap",shortest_steps:d,shortest_optimum:a.lower,lower_bound:lower,upper_bound:upper,absolute_gap:Math.max(0,upper-lower),relative_gap:Math.max(0,upper-lower)/upper,solution_steps:path.length,solution_cvar:cvar(path),solution_path:path.map(i=>keys[i]),detour_lower_bound:extra?.lower??null,detour_relaxed_simple:extra?.simple??null,layered_states:a.states+(extra?.states??0),thresholds:a.thresholds+(extra?.thresholds??0)});
 }
 const valid=records.filter(r=>r.upper_bound!==undefined);
 return {site:site.site,source_sha:site.sha,scans:scans.length,free_cells:N,min_risk:minRisk,attempts:records.length,reachable:valid.length,certified:valid.filter(r=>r.status==="certified_within_1e-8").length,mean_absolute_gap:valid.reduce((s,r)=>s+r.absolute_gap,0)/valid.length,max_absolute_gap:Math.max(...valid.map(r=>r.absolute_gap)),records};
}
const manifest=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
const sites=manifest.sites.map(s=>{const b=fs.readFileSync(path.join(process.argv[3],path.basename(s.path)));if(b.length!==s.bytes||crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')!==s.sha)throw Error('source identity mismatch');return evaluate(b.toString('utf8'),s)});
console.log(JSON.stringify(sites,null,2));
