// Candidate-set CVaR optimization over real LiDAR occupancy scores.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
function evaluate(raw, archived){
 const scans=Object.entries(JSON.parse(raw).map).map(([t,s])=>({...s,t:+t})).sort((a,b)=>a.t-b.t);
 if(scans.length!==archived.scans||scans.some(s=>![s.t,s.x,s.y,s.theta].every(Number.isFinite)||!Array.isArray(s.range)||s.range.length<2||s.range.some(r=>!Number.isFinite(r))))throw Error("bad scan");
 function map(rows){const m=new Map();for(const s of rows){const obs=new Map();let x=Math.floor(s.x/.25),y=Math.floor(s.y/.25);for(let i=0;i<s.range.length;i+=2){const r=s.range[i];if(r<=.05)continue;const a=s.theta-Math.PI/2+Math.PI*i/(s.range.length-1),d=Math.min(r,8),X=Math.floor((s.x+d*Math.cos(a))/.25),Y=Math.floor((s.y+d*Math.sin(a))/.25);let u=x,v=y,dx=Math.abs(X-u),dy=-Math.abs(Y-v),sx=u<X?1:-1,sy=v<Y?1:-1,e=dx+dy;while(true){const k=u+","+v,last=u===X&&v===Y,hit=+(last&&r<8);if(hit||!obs.has(k))obs.set(k,hit);if(last)break;const ee=2*e;if(ee>=dy){e+=dy;u+=sx}if(ee<=dx){e+=dx;v+=sy}}}for(const [k,h] of obs){const z=m.get(k)||[0,0];z[h]++;m.set(k,z)}}return m}
 const cut=Math.floor(scans.length/2),prior=map(scans.slice(0,cut)),later=map(scans.slice(cut));
 const prob=z=>(z[1]+1)/(z[0]+z[1]+2),n=z=>z[0]+z[1];
 const free=new Map([...prior].filter(([k,z])=>n(z)>=3&&prob(z)<=.35).map(([k,z])=>[k,prob(z)]));
 if(free.size!==archived.eligible_free_cells)throw Error("map count mismatch");
 const labels=new Map();for(const [k,z] of later){if(!prior.has(k)||n(prior.get(k))<3||n(z)<3)continue;const q=prob(z);if(q<=.35||q>=.65)labels.set(k,+(q>=.65));}
 if(labels.size!==archived.comparable_cells)throw Error("label count mismatch");
 const neighbors=new Map([...free.keys()].map(k=>{const [x,y]=k.split(",").map(Number);return [k,[[x+1,y],[x-1,y],[x,y+1],[x,y-1]].map(a=>a.join(",")).filter(a=>free.has(a))]}));
 function search(start,goal,weight,threshold){let d=new Map([[start,0]]),parent=new Map(),heap=[],serial=0;function less(a,b){return a[0]<b[0]||(a[0]===b[0]&&a[1]<b[1]);}function push(v){let i=heap.length;heap.push(v);while(i){let j=(i-1)>>1;if(!less(v,heap[j]))break;heap[i]=heap[j];i=j;}heap[i]=v;}function pop(){let r=heap[0],v=heap.pop();if(heap.length){let i=0;while(i*2+1<heap.length){let j=i*2+1;if(j+1<heap.length&&less(heap[j+1],heap[j]))j++;if(!less(heap[j],v))break;heap[i]=heap[j];i=j;}heap[i]=v;}return r;}push([0,serial++,start]);while(heap.length){let [cost,,u]=pop();if(d.get(u)!==cost)continue;if(u===goal){let path=[];while(u!==start){path.push(u);u=parent.get(u);}return path.reverse();}for(let v of neighbors.get(u)){let c=cost+1+weight*Math.max(0,free.get(v)-threshold);if(c<(d.get(v)??Infinity)){d.set(v,c);parent.set(v,u);push([c,serial++,v]);}}}return null;}
 function tail(values,alpha){const sorted=[...values].sort((a,b)=>b-a),mass=(1-alpha)*sorted.length,k=Math.floor(mass);return (sorted.slice(0,k).reduce((a,b)=>a+b,0)+(mass-k)*(sorted[k]??0))/mass;}
 function score(p){let values=p.map(k=>free.get(k)),observed=p.filter(k=>labels.has(k));return {steps:p.length,prior_score:values.reduce((a,b)=>a+b,0),cvar90:tail(values,.9),later_observed:observed.length,later_occupied:observed.reduce((a,k)=>a+labels.get(k),0),later_unknown:p.length-observed.length};}
 const trials=[];for(const t of archived.trials){const p=search(t.start,t.goal,0,0);if(Boolean(p)!==Boolean(t.distance))throw Error("reachability mismatch");if(!p){trials.push({start:t.start,goal:t.goal,status:"blocked"});continue}
 const base=score(p),risk=score(search(t.start,t.goal,8,0));for(const [s,old] of [[base,t.distance],[risk,t.risk]])for(const k of ["steps","prior_score","later_observed","later_occupied","later_unknown"])if(Math.abs(s[k]-old[k])>1e-8)throw Error("baseline mismatch "+k);
 const paths=new Map();for(const [w,q] of [[0,0],[1,0],[2,0],[4,0],[8,0],[16,0],[32,0],[64,0],[16,.1],[32,.1],[64,.1],[16,.2],[32,.2],[64,.2],[64,.3]]){let p=search(t.start,t.goal,w,q);if(!p)throw Error("candidate missing");paths.set(p.join("|"),p)}
 const candidates=[...paths.values()].map(score),selected={};
 for(const lambda of [10,40,100]){const value=s=>s.steps+lambda*s.cvar90;const best=candidates.reduce((a,b)=>value(b)<value(a)-1e-10?b:a);if(value(best)>value(base)+1e-8||value(best)>value(risk)+1e-8)throw Error("candidate optimum mismatch");selected[lambda]={...best,objective:value(best)}}
 trials.push({start:t.start,goal:t.goal,status:"reachable",candidate_count:candidates.length,baseline:base,additive:risk,selected});
 }
 const valid=trials.filter(t=>t.status==="reachable");let summary={};for(const k of ["baseline","additive","10","40","100"]){let rows=valid.map(t=>t[k]??t.selected[k]);summary[k]=Object.fromEntries(["steps","prior_score","cvar90","later_observed","later_occupied","later_unknown"].map(f=>[f,rows.reduce((s,r)=>s+r[f],0)/rows.length]));summary[k].total_later_occupied=rows.reduce((s,r)=>s+r.later_occupied,0);summary[k].total_later_observed=rows.reduce((s,r)=>s+r.later_observed,0);}
 return {scans:scans.length,attempts:trials.length,reachable:valid.length,unique_candidates:valid.reduce((s,t)=>s+t.candidate_count,0),baseline_checks:valid.length*2*5,summary,trials};
}
const manifest=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
const sites=manifest.sites.map(s=>{
 const raw=fs.readFileSync(path.join(process.argv[3],path.basename(s.path)));
 if(raw.length!==s.bytes||crypto.createHash('sha1').update('blob '+raw.length+'\0').update(raw).digest('hex')!==s.sha)throw Error('source identity mismatch');
 return {site:s.site,path:s.path,sha:s.sha,...evaluate(raw.toString('utf8'),s)};
});
console.log(JSON.stringify(sites,null,2));
