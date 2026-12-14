// Real LiDAR bounded exact simple-path CVaR search.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
function exact(raw,archived){
 const scans=Object.entries(JSON.parse(raw).map).map(([t,s])=>({...s,t:+t})).sort((a,b)=>a.t-b.t);
 if(scans.length!==archived.scans||scans.some(s=>![s.t,s.x,s.y,s.theta].every(Number.isFinite)||!Array.isArray(s.range)||s.range.length<2||s.range.some(r=>!Number.isFinite(r))))throw Error("bad scan");
 function map(rows){const m=new Map();for(const s of rows){const obs=new Map();let x=Math.floor(s.x/.25),y=Math.floor(s.y/.25);for(let i=0;i<s.range.length;i+=2){const r=s.range[i];if(r<=.05)continue;const a=s.theta-Math.PI/2+Math.PI*i/(s.range.length-1),d=Math.min(r,8),X=Math.floor((s.x+d*Math.cos(a))/.25),Y=Math.floor((s.y+d*Math.sin(a))/.25);let u=x,v=y,dx=Math.abs(X-u),dy=-Math.abs(Y-v),sx=u<X?1:-1,sy=v<Y?1:-1,e=dx+dy;while(true){const k=u+","+v,last=u===X&&v===Y,hit=+(last&&r<8);if(hit||!obs.has(k))obs.set(k,hit);if(last)break;const ee=2*e;if(ee>=dy){e+=dy;u+=sx}if(ee<=dx){e+=dx;v+=sy}}}for(const [k,h] of obs){const z=m.get(k)||[0,0];z[h]++;m.set(k,z)}}return m}
 const cut=Math.floor(scans.length/2),prior=map(scans.slice(0,cut)),later=map(scans.slice(cut));
 const prob=z=>(z[1]+1)/(z[0]+z[1]+2),n=z=>z[0]+z[1];
 const free=new Map([...prior].filter(([k,z])=>n(z)>=3&&prob(z)<=.35).map(([k,z])=>[k,prob(z)]));
 if(free.size!==archived.eligible_free_cells)throw Error("map count mismatch");
 const labels=new Map();for(const [k,z] of later){if(!prior.has(k)||n(prior.get(k))<3||n(z)<3)continue;const q=prob(z);if(q<=.35||q>=.65)labels.set(k,+(q>=.65));}
 if(labels.size!==archived.comparable_cells)throw Error("label count mismatch");
 const keys=[...free.keys()],ids=new Map(keys.map((k,i)=>[k,i])),risk=keys.map(k=>free.get(k)),minRisk=Math.min(...risk),nb=keys.map(k=>{const [x,y]=k.split(",").map(Number);return [[x+1,y],[x-1,y],[x,y+1],[x,y-1]].map(a=>ids.get(a.join(","))).filter(a=>a!==undefined)});
 function tail(v){const sorted=[...v].sort((a,b)=>b-a),mass=.1*sorted.length,k=Math.floor(mass);return (sorted.slice(0,k).reduce((a,b)=>a+b,0)+(mass-k)*(sorted[k]??0))/mass;}
 function score(p){let cvar90=tail(p.map(k=>risk[k])),observed=p.filter(k=>labels.has(keys[k]));return {steps:p.length,cvar90,objective:p.length+10*cvar90,later_observed:observed.length,later_occupied:observed.reduce((a,k)=>a+labels.get(keys[k]),0),later_unknown:p.length-observed.length};}
 const records=[];const budget=100000;
 for(const t of archived.trials){
  let s=ids.get(t.start),g=ids.get(t.goal),begin=Date.now();
  let d=new Int32Array(keys.length);d.fill(-1);d[g]=0;let q=[g];for(let i=0;i<q.length;i++){for(let v of nb[q[i]])if(d[v]<0){d[v]=d[q[i]]+1;q.push(v)}}
  if((d[s]>=0)!==Boolean(t.distance))throw Error("reachability mismatch");
  if(d[s]<0){records.push({start:t.start,goal:t.goal,status:"blocked",elapsed_ms:Date.now()-begin});continue}
  if(d[s]!==t.distance.steps)throw Error("BFS mismatch");
  let p=[],u=s;while(u!==g){u=nb[u].filter(v=>d[v]===d[u]-1).sort((a,b)=>risk[a]-risk[b]||a-b)[0];p.push(u)}
  let best=score(p),bestPath=p.slice(),baseline=best,vis=new Uint8Array(keys.length),stack=[],explored=0,stopped=false;vis[s]=1;
  const order=nb.map(a=>[...a].sort((x,y)=>d[x]-d[y]||risk[x]-risk[y]||x-y));
  function dfs(u){
   if(stopped)return;if(++explored>budget){stopped=true;return;}
   if(d[u]<0||stack.length+d[u]+10*minRisk>best.objective+1e-10)return;
   if(u===g){let z=score(stack);if(z.objective<best.objective-1e-10){best=z;bestPath=stack.slice()}return}
   for(let v of order[u]){if(vis[v]||d[v]<0||stack.length+1+d[v]+10*minRisk>best.objective+1e-10)continue;vis[v]=1;stack.push(v);dfs(v);stack.pop();vis[v]=0;if(stopped)break;}
  }
  dfs(s);if(bestPath.length!==new Set(bestPath).size||bestPath.includes(s)||bestPath.at(-1)!==g)throw Error("invalid path");
  records.push({start:t.start,goal:t.goal,status:stopped?"budget_exhausted":"certified_global_simple_path_optimum",explored:Math.min(explored,budget),elapsed_ms:Date.now()-begin,shortest_path:baseline,solution:best});
 }
 const valid=records.filter(r=>r.solution),cert=valid.filter(r=>r.status==="certified_global_simple_path_optimum");
 const mean=(a,f)=>a.length?a.reduce((s,r)=>s+f(r),0)/a.length:null;
 return {scans:scans.length,attempts:records.length,reachable:valid.length,certified:cert.length,budget_exhausted:valid.length-cert.length,states:valid.reduce((s,r)=>s+r.explored,0),improved:valid.filter(r=>r.solution.objective<r.shortest_path.objective-1e-10).length,certified_mean_shortest_cvar:mean(cert,r=>r.shortest_path.cvar90),certified_mean_optimal_cvar:mean(cert,r=>r.solution.cvar90),certified_mean_shortest_steps:mean(cert,r=>r.shortest_path.steps),certified_mean_optimal_steps:mean(cert,r=>r.solution.steps),elapsed_ms:valid.reduce((s,r)=>s+r.elapsed_ms,0),records};
}
const manifest=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
const sites=manifest.sites.map(s=>{
 const raw=fs.readFileSync(path.join(process.argv[3],path.basename(s.path)));
 if(raw.length!==s.bytes||crypto.createHash('sha1').update('blob '+raw.length+'\0').update(raw).digest('hex')!==s.sha)throw Error('source identity mismatch');
 return {site:s.site,path:s.path,sha:s.sha,...exact(raw.toString('utf8'),s)};
});
console.log(JSON.stringify(sites,null,2));
